import socket

from direct.gui.DirectGui import DirectFrame, DirectButton, OnscreenText
from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import TextNode, TransparencyAttrib

SERVEUR_HOST      = '127.0.0.1'
SERVEUR_PORT      = 5555
TIMEOUT_CONNEXION = 3


class MenuPrincipal:
    def __init__(self, app, callback_lancer_jeu):
        self.app      = app
        self.callback = callback_lancer_jeu
        self.socket   = None

        self.background = OnscreenImage(
            image='../Image/fond2.png',
            parent=self.app.render2d,
            pos=(0, 0, 0),
            scale=(1, 1, 1),
        )
        self.background.setTransparency(TransparencyAttrib.MAlpha)

        self.frame = DirectFrame(
            frameColor=(0, 0, 0, 0.70),
            frameSize=(-0.55, 0.55, -0.45, 0.50),
            pos=(0, 0, 0),
        )

        OnscreenText(
            text="ZOMBIE MULTIPLAYER",
            parent=self.frame,
            pos=(0, 0.33),
            scale=0.10,
            fg=(1, 0.15, 0.15, 1),
            shadow=(0, 0, 0, 1),
            shadowOffset=(0.004, 0.004),
            align=TextNode.ACenter,
        )

        self.label_statut = OnscreenText(
            text=f"Serveur : {SERVEUR_HOST}:{SERVEUR_PORT}",
            parent=self.frame,
            pos=(0, -0.30),
            scale=0.048,
            fg=(0.7, 0.7, 0.7, 1),
            align=TextNode.ACenter,
            mayChange=True,
        )

        self.bouton_jouer = DirectButton(
            text="Rejoindre le serveur",
            parent=self.frame,
            scale=0.09,
            pos=(0, 0, 0.05),
            frameSize=(-3.2, 3.2, -0.65, 0.90),
            frameColor=(0.08, 0.06, 0.06, 0.85),
            text_fg=(1.0, 0.88, 0.80, 1.0),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=1,
            rolloverSound=None,
            clickSound=None,
            command=self.clic_jouer,
        )

        DirectButton(
            text="Quitter",
            parent=self.frame,
            scale=0.09,
            pos=(0, 0, -0.15),
            frameSize=(-3.2, 3.2, -0.65, 0.90),
            frameColor=(0.55, 0.05, 0.05, 0.85),
            text_fg=(1.0, 0.88, 0.80, 1.0),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=1,
            rolloverSound=None,
            clickSound=None,
            command=self.app.userExit,
        )

        OnscreenText(
            text="VERSION 1.0",
            parent=self.app.render2d,
            pos=(0.96, -0.93),
            scale=0.050,
            fg=(1, 1, 1, 0.75),
            shadow=(0, 0, 0, 0.7),
            align=TextNode.ARight,
        )

    def clic_jouer(self):
        self._set_statut("Connexion en cours...", couleur=(1, 0.8, 0.2, 1))
        self.bouton_jouer["state"] = 1
        self.app.taskMgr.doMethodLater(
            0.05, self._tenter_connexion, "tentative_connexion"
        )

    def _tenter_connexion(self, task):
        """
        Sépare clairement :
        - les erreurs RÉSEAU  (ConnectionRefusedError, timeout, OSError, serveur plein)
        - les erreurs JEU     (assets manquants, etc.) → propagées via callback
        """
        sock      = None
        joueur_id = None

        # Connexion TCP 
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(TIMEOUT_CONNEXION)
            sock.connect((SERVEUR_HOST, SERVEUR_PORT))

            # Lit l'ID 
            raw = b""
            while b"\n" not in raw:
                chunk = sock.recv(64)
                if not chunk:
                    raise ValueError("Le serveur a fermé la connexion sans envoyer d'ID.")
                raw += chunk

            joueur_id = raw.split(b"\n")[0].decode('utf-8').strip()

            # Serveur plein ?
            if joueur_id == "FULL":
                self._erreur_reseau(
                    "Serveur complet (4 joueurs max).\nReessayez plus tard."
                )
                sock.close()
                return task.done

            if not joueur_id:
                raise ValueError("Le serveur n'a pas envoyé d'ID valide.")

            print(f"[MENU] Connexion réussie — ID : {joueur_id}")
            self._set_statut(f"Connecté ! ID : {joueur_id}", couleur=(0.2, 1, 0.2, 1))
            sock.setblocking(False)
            self.socket = sock

        except ConnectionRefusedError:
            self._erreur_reseau(
                "Serveur introuvable.\nLancez serveur.py d'abord."
            )
            return task.done
        except socket.timeout:
            self._erreur_reseau(
                f"Délai dépassé ({TIMEOUT_CONNEXION}s).\nServeur inaccessible."
            )
            return task.done
        except OSError as e:
            self._erreur_reseau(f"Erreur réseau : {e}")
            return task.done
        except ValueError as e:
            self._erreur_reseau(str(e))
            if sock:
                sock.close()
            return task.done

        # Lancement du monde 
        try:
            self.cacher()
            self.callback(sock, joueur_id)

        except Exception as e:
            print(f"[MONDE] Erreur au chargement : {e}")
            self._erreur_jeu(str(e))
            try:
                sock.close()
            except Exception:
                pass

        return task.done

    def _erreur_reseau(self, message):
        print(f"[MENU] Échec réseau : {message}")
        self._set_statut(message, couleur=(1, 0.3, 0.3, 1))
        self.bouton_jouer["state"] = 0
        self.background.show()
        self.frame.show()

    def _erreur_jeu(self, message):
        self._set_statut(
            f"Erreur au chargement :\n{message[:80]}",
            couleur=(1, 0.5, 0.1, 1)
        )
        self.bouton_jouer["state"] = 0
        self.background.show()
        self.frame.show()

    def _set_statut(self, texte, couleur=(0.7, 0.7, 0.7, 1)):
        self.label_statut.setText(texte)
        self.label_statut.setFg(couleur)

    def cacher(self):
        self.background.hide()
        self.frame.hide()