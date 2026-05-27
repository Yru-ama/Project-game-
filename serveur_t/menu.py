import socket
import json
import os

from direct.gui.DirectGui import DirectFrame, DirectButton, OnscreenText
from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import TextNode, TransparencyAttrib

SERVEUR_PORT      = 5555
DISCOVERY_PORT    = 5556
TIMEOUT_DISCOVERY = 2.0   # secondes d'attente pour la réponse UDP
TIMEOUT_CONNEXION = 3


class PageManuel:
    def __init__(self, app, callback_retour):
        self.app = app
        self.callback_retour = callback_retour

        # --- SÉCURITÉ IMAGE ---
        chemin_image = 'Image/fond_manuel.png'
        if not os.path.exists(chemin_image):
            print(f"⚠️ ATTENTION : Le fichier '{chemin_image}' est introuvable ! Le jeu risque de crasher.")
            # Si l'image n'existe pas, on met un fond noir par défaut pour éviter le crash
            self.background = DirectFrame(frameColor=(0, 0, 0, 1), frameSize=(-1, 1, -1, 1))
        else:
            self.background = OnscreenImage(
                image=chemin_image,
                parent=self.app.render2d,
                pos=(0, 0, 0),
                scale=(1, 1, 1),
            )
            self.background.setTransparency(TransparencyAttrib.MAlpha)

        # Conteneur principal translucide
        self.main_frame = DirectFrame(
            frameColor=(0, 0, 0, 0.65), 
            frameSize=(-1.2, 1.2, -0.9, 0.9),
            pos=(0, 0, 0)
        )

        # --- CATÉGORIE : TOUCHES ---
        OnscreenText(
            text="TOUCHES", 
            parent=self.main_frame, 
            pos=(0, 0.75), 
            scale=0.08, 
            fg=(1, 0.85, 0.2, 1), 
            shadow=(0, 0, 0, 1),
            align=TextNode.ACenter
        )

        touches = [
            ("Z", "Avancer"), ("S", "Reculer"), ("Q", "Gauche"),
            ("D", "Droite"), ("Tab", "Changer arme"), ("Clic G", "Tirer"),
            ("Molette", "Zoom"), ("Espace", "Sauter"), ("E", "Emote (coucou)")
        ]

        for i, (touche, action) in enumerate(touches):
            col = (i % 3) - 1
            row = (i // 3)
            
            DirectFrame(
                parent=self.main_frame,
                text=f"{touche} : {action}",
                scale=0.045,
                pos=(col * 0.65, 0, 0.50 - (row * 0.18)),
                frameSize=(-6.0, 6.0, -0.75, 0.75),
                frameColor=(0.55, 0.40, 0.20, 0.95),
                text_fg=(0.15, 0.10, 0.05, 1.0),
                text_pos=(0, -0.15),
                text_shadow=(0, 0, 0, 0.9),
                relief=5
            )

        # --- CATÉGORIE : GUIDE ---
        OnscreenText(
            text="GUIDE", 
            parent=self.main_frame, 
            pos=(0, -0.08), 
            scale=0.08, 
            fg=(1, 0.85, 0.2, 1), 
            shadow=(0, 0, 0, 1),
            align=TextNode.ACenter
        )

        DirectFrame(
            parent=self.main_frame,
            text="Lorsque vous appuyez sur « Jouer »,\nvous pouvez passer l'histoire en appuyant sur la touche ESPACE.",
            scale=0.045,
            pos=(0, 0, -0.25),
            frameSize=(-17.0, 17.0, -1.6, 1.6),
            frameColor=(0.55, 0.40, 0.20, 0.95),
            text_fg=(0.15, 0.10, 0.05, 1.0),
            text_pos=(0, -0.10),
            text_shadow=(0, 0, 0, 0.9),
            relief=5
        )

        # Bouton Retour
        self.bouton_retour = DirectButton(
            text="Retour au Menu",
            parent=self.main_frame,
            scale=0.09,
            pos=(0, 0, -0.65),
            frameSize=(-4.2, 4.2, -0.65, 0.90),
            frameColor=(0.55, 0.40, 0.20, 0.95),
            text_fg=(0.15, 0.10, 0.05, 1.0),
            text_pos=(0, -0.15),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=5,
            command=self.detruire
        )

    def detruire(self):
        self.background.destroy()
        self.main_frame.destroy()
        self.callback_retour()


class MenuPrincipal:
    def __init__(self, app, callback_lancer_jeu):
        self.app           = app
        self.callback      = callback_lancer_jeu
        self.socket        = None
        self.serveur_host  = None

        self.background = OnscreenImage(
            image='Image/image.png',
            parent=self.app.render2d,
            pos=(0, 0, 0),
            scale=(1, 1, 1),
        )
        self.background.setTransparency(TransparencyAttrib.MAlpha)

        self.frame = DirectFrame(
            frameColor=(0, 0, 0, 0.0),
            frameSize=(-0.55, 0.55, -0.45, 0.50),
            pos=(0, 0, 0),
        )

        OnscreenText(
            text="Z-VILLAGE",
            parent=self.frame,
            pos=(0, 0.33),
            scale=0.10,
            fg=(1, 0.85, 0.2, 1),
            shadow=(0, 0, 0, 1),
            shadowOffset=(0.004, 0.004),
            align=TextNode.ACenter,
        )

        self.label_statut = OnscreenText(
            text="Appuyez sur « Jouer » pour chercher le serveur",
            parent=self.frame,
            pos=(0, -0.60),
            scale=0.042,
            fg=(0.7, 0.7, 0.7, 1),
            align=TextNode.ACenter,
            mayChange=True,
        )

        # 1. Bouton Jouer
        self.bouton_jouer = DirectButton(
            text="Jouer",
            parent=self.frame,
            scale=0.09,
            pos=(0, 0, 0.00),
            frameSize=(-3.2, 3.2, -0.65, 0.90),
            frameColor=(0.55, 0.40, 0.20, 0.95),
            text_fg=(0.15, 0.10, 0.05, 1.0),
            text_pos=(0, -0.15),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=5,
            rolloverSound=None,
            clickSound=None,
            command=self.clic_jouer,
        )

        # 2. Bouton Manuel
        self.bouton_manuel = DirectButton(
            text="Manuel d'utilisation",
            parent=self.frame,
            scale=0.09,
            pos=(0, 0, -0.20),
            frameSize=(-5.2, 5.2, -0.65, 0.90),
            frameColor=(0.55, 0.40, 0.20, 0.95),
            text_fg=(0.15, 0.10, 0.05, 1.0),
            text_pos=(0, -0.15),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=5,
            rolloverSound=None,
            clickSound=None,
            command=self.ouvrir_manuel,
        )

        # 3. Bouton Quitter
        DirectButton(
            text="Quitter",
            parent=self.frame,
            scale=0.09,
            pos=(0, 0, -0.40),
            frameSize=(-3.2, 3.2, -0.65, 0.90),
            frameColor=(0.55, 0.40, 0.20, 0.95),
            text_fg=(0.15, 0.10, 0.05, 1.0),
            text_pos=(0, -0.15),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=5,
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

        # Musique
        self.music = self.app.loader.loadSfx("Son/forest.ogg")
        self.music.setLoop(True)
        self.music.setVolume(0.5)
        self.music.play()

    # --- CES FONCTIONS DOIVENT RESTER ALIGNÉES ICI ---
    def ouvrir_manuel(self):
        self.frame.hide()
        self.background.hide()
        self.page_manuel = PageManuel(self.app, self.afficher_menu)

    def afficher_menu(self):
        self.frame.show()
        self.background.show()

    def clic_jouer(self):
        # Laisse ton code de connexion serveur ici !
        pass
        
    # ─────────────────────────────────────────────────────────────────────────
    # Découverte automatique UDP
    # Envoie un broadcast sur le réseau local et attend la réponse du serveur.
    # Retourne l'IP (str) si trouvé, None sinon.
    # ─────────────────────────────────────────────────────────────────────────
    def _decouvrir_serveur(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(TIMEOUT_DISCOVERY)
        try:
            sock.sendto(b"Z-VILLAGE-DISCOVER",
                        ('<broadcast>', DISCOVERY_PORT))
            data, addr = sock.recvfrom(1024)
            info = json.loads(data.decode('utf-8'))
            print(f"[DISCOVERY] Serveur trouvé : {info}")
            return info["host"]
        except socket.timeout:
            return None
        except Exception as e:
            print(f"[DISCOVERY] Erreur : {e}")
            return None
        finally:
            sock.close()

    # ─────────────────────────────────────────────────────────────────────────

    def clic_jouer(self):
        self._set_statut("Recherche d'un serveur sur le réseau...",
                         couleur=(1, 0.8, 0.2, 1))
        self.bouton_jouer["state"] = 1
        # Laisser Panda3D afficher le message avant de bloquer sur l'UDP
        self.app.taskMgr.doMethodLater(
            0.05, self._tenter_connexion, "tentative_connexion"
        )

    def _tenter_connexion(self, task):
        sock      = None
        joueur_id = None

        # ── Étape 1 : découverte UDP ──────────────────────────────────────────
        host = self._decouvrir_serveur()
        if host is None:
            self._erreur_reseau(
                f"Aucun serveur trouvé sur le réseau local.\n"
                "Vérifiez que serveur.py est lancé."
            )
            return task.done

        self.serveur_host = host
        self._set_statut(f"Serveur trouvé : {host} — connexion...",
                         couleur=(1, 0.8, 0.2, 1))

        # ── Étape 2 : connexion TCP ───────────────────────────────────────────
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(TIMEOUT_CONNEXION)
            sock.connect((host, SERVEUR_PORT))

            raw = b""
            while b"\n" not in raw:
                chunk = sock.recv(64)
                if not chunk:
                    raise ValueError("Le serveur a fermé la connexion sans envoyer d'ID.")
                raw += chunk

            joueur_id = raw.split(b"\n")[0].decode('utf-8').strip()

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
                f"Serveur trouvé ({host}) mais connexion refusée.\n"
                "Vérifiez le pare-feu sur le port 5555."
            )
            return task.done
        except socket.timeout:
            self._erreur_reseau(
                f"Délai dépassé ({TIMEOUT_CONNEXION}s) — {host} inaccessible."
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
        
        # ── Étape 3 : lancement de l'introduction (puis du monde) ─────────────
        try:
            self.cacher()
            # On lance l'intro en lui passant la connexion réseau et le jeu (self.callback)
            IntroStarWars(self.app, sock, joueur_id, self.callback)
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
        self.music.stop()
        self.background.hide()
        self.frame.hide()

from panda3d.core import NodePath, TextNode

class IntroStarWars:
    from panda3d.core import NodePath, TextNode, Filename
import os

class IntroStarWars:
    def __init__(self, app, sock, joueur_id, callback_fin):
        self.app = app
        self.sock = sock
        self.joueur_id = joueur_id
        self.callback_fin = callback_fin

        # 1. On force le fond en noir complet
        self.app.win.setClearColor((0, 0, 0, 1))

        # ──LA MUSIQUE ───────────────────────────────────────
        # On charge et on lance la musique de l'intro directement
        self.music_intro = self.app.loader.loadSfx("Son/tomomi_kato-improvisation_198-525614.ogg")
        self.music_intro.setLoop(False)
        self.music_intro.setVolume(1.0)
        self.music_intro.play()
        # ─────────────────────────────────────────────────────────────────────

        # 2. Point d'ancrage 3D incliné
        self.intro_node = NodePath("IntroNode")
        self.intro_node.reparentTo(self.app.render)
        self.intro_node.setPos(0, 20, -4)
        self.intro_node.setP(-35) 

        # 3. Création du texte (TextNode corrigé)
        self.text_node = TextNode("TexteStarWars")
        self.text_node.setText(
            "Il y a bien longtemps, dans un village\n"
            "lointain, très lointain...\n\n"
            "EPISODE I\n"
            "Le maire du village tomba malade, très malade.\n\n"
            "Le reste du village ne prêta guère d'attention à cette pathologie,\n"
            "car au premier regard elle semblait bien ordinaire, \n"
            "on aurait dit une simple fièvre.\n"
            "Jusqu'au jour où... Il mourut.\n"
            "Mais à l'instant où son cœur arrêta de battre dans sa poitrine,\n"
            "il se leva. Hélas ! Le regard vide.\n"
            "En un instant, il se jeta sur ses plus proches amis et les dévora.\n"
            "Sa femme, ses enfants ainsi que le médecin eurent le temps de prendre la fuite.\n"
            "Le domicile du Maire fut scellé,\n"
            "mais les proches du défunt furent tous contaminés.\n\n"
            "Tous dans ce village sont morts, contaminés par cet étrange virus,\n"
            "sans que personne en dehors du village ne s'en rende compte.\n\n"
            "Deux semaines après cette tragédie, tu as eu le malheur de t'y rendre.\n"
            "Le village se trouvait sur le chemin de ta randonnée, \n"
            "toi qui cherchais simplement à boire et à manger,\n"
            "tu ne savais pas encore où tu allais mettre les pieds...\n\n"
            "C'est ici que ton aventure commence..."
        )
        self.text_node.setAlign(TextNode.ACenter)
        self.text_node.setTextColor(1, 0.85, 0.2, 1)

        # 4. Association au NodePath
        self.text_path = self.intro_node.attachNewNode(self.text_node)
        self.text_path.setScale(0.35)

        # 5. Animation et commandes
        self.vitesse_defilement = 0.001  # unités par seconde
        self.limite_hauteur = 30.0
        self.app.taskMgr.add(self._animer_intro, "AnimationIntroStarWars")
        self.app.accept("space", self._terminer_intro)

    def _animer_intro(self, task):
        self.text_path.setZ(self.text_path.getZ() + self.vitesse_defilement * task.time)
        if self.text_path.getZ() > self.limite_hauteur:
            self._terminer_intro()
            return task.done
        return task.cont

    def _terminer_intro(self):
        # On coupe la musique proprement si elle a réussi à se lancer
        if hasattr(self, 'music_intro') and self.music_intro:
            self.music_intro.stop()

        self.app.taskMgr.remove("AnimationIntroStarWars")
        self.app.ignore("space")
        self.intro_node.removeNode()
        # Lance enfin le jeu
        self.callback_fin(self.sock, self.joueur_id)