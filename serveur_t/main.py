from direct.showbase.ShowBase import ShowBase
from panda3d.core import WindowProperties
from menu import MenuPrincipal
from monde import MondeJeu
 
 
class MonJeuMultijoueur(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
 
        # ── Fenêtre menu carrée (adaptée à fond2.png) ─────────────────────────
        props = WindowProperties()
        props.setTitle("Z-Village")
        props.setSize(1024, 1024)
        props.setFixedSize(True)
        self.win.requestProperties(props)
 
        self.menu = MenuPrincipal(self, self.lancer_la_partie)
 
    def lancer_la_partie(self, socket_ouvert, joueur_id):
        """
        Appelée par le menu APRÈS une connexion TCP réussie.
        Reçoit le socket déjà ouvert et l'ID du joueur pour les transmettre à MondeJeu.
        """
        # ── Passer en 16:9 ────────────────────────────────────────────────────
        props = WindowProperties()
        props.setTitle(f"Z-Village — Joueur {joueur_id}")
        props.setSize(1280, 720)
        props.setFixedSize(False)
        self.win.requestProperties(props)
 
        # ── Lancer le monde avec le socket et l'ID déjà connus ────────────────
        self.monde = MondeJeu(self, socket_ouvert, joueur_id)
 
 
if __name__ == "__main__":
    app = MonJeuMultijoueur()
    app.run()