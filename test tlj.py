from direct.showbase.ShowBase import ShowBase
from direct.showbase.DirectObject import DirectObject
from direct.showbase.ShowBaseGlobal import globalClock
from direct.task import Task
from direct.gui.DirectGui import DirectFrame, DirectButton, OnscreenText
from direct.gui.OnscreenImage import OnscreenImage
 
from panda3d.core import (
    Vec3, TextNode, WindowProperties, TransparencyAttrib,
    AmbientLight, ClockObject
)
 
# ── Dimensions de la fenêtre (image carrée 1:1) ──────────────────────────────
WIN_W, WIN_H = 900, 900
 
 
# =============================================================================
# JOUEUR
# =============================================================================
 
class Joueur(DirectObject):
    def __init__(self, loader_du_jeu):
        self.position  = Vec3(0, 0, 0)
        self.rotation  = Vec3(0, 0, 0)
 
        self.model = loader_du_jeu.loadModel("models/smiley")
 
        self.vitesse           = 5
        self.direction         = Vec3(0, 1, 0)
        self.acceleration      = Vec3(0, 0, 0)
 
        self.saut              = False
        self.vitesse_verticale = 0
 
        self.santé = 100
        self.nom   = ""
 
        super().__init__()
 
        self.keymap = {
            "avancer":  False,
            "reculer":  False,
            "gauche":   False,
            "droit":    False,
            "sauter":   False,
            "attaquer": False,
            "utiliser": False,
        }
 
        self.accept("fleche_haut",       self.set_key, ["avancer", True])
        self.accept("fleche_haut-up",    self.set_key, ["avancer", False])
        self.accept("fleche_bas",        self.set_key, ["reculer", True])
        self.accept("fleche_bas-up",     self.set_key, ["reculer", False])
        self.accept("fleche_gauche",     self.set_key, ["gauche",  True])
        self.accept("fleche_gauche-up",  self.set_key, ["gauche",  False])
        self.accept("fleche_droite",     self.set_key, ["droit",   True])
        self.accept("fleche_droite-up",  self.set_key, ["droit",   False])
        self.accept("espace",            self.set_key, ["sauter",  True])
        self.accept("espace-up",         self.set_key, ["sauter",  False])
 
    def set_key(self, key, value):
        self.keymap[key] = value
 
    def deplacement(self, direction, dt):
        if self.keymap["avancer"]: self.acceleration.x =  self.vitesse * dt
        if self.keymap["reculer"]: self.acceleration.x = -self.vitesse * dt
        if self.keymap["gauche"]:  self.acceleration.y = -self.vitesse * dt
        if self.keymap["droit"]:   self.acceleration.y =  self.vitesse * dt
        self.position += self.acceleration
 
    def sauter(self):
        pass
 
    def tourner(self, x, y):
        self.rotation.y += y
 
    def interagir(self):
        self.accept("mouse1",    self.set_key, ["attaquer", True])
        self.accept("mouse1-up", self.set_key, ["attaquer", False])
        self.accept("e",         self.set_key, ["utiliser", True])
        self.accept("e-up",      self.set_key, ["utiliser", False])
 
    def update_joueur(self, task):
        dt = globalClock.getDt()
        self.deplacement(self.direction, dt)
        self.sauter()
        return task.cont
 
 
# =============================================================================
# MOB
# =============================================================================
 
class MOB:
    def __init__(self):
        self.position = Vec3(0, 0, 0)
        self.rotation = Vec3(0, 0, 0)
        self.santé    = 100
        self.nom      = "abdoulaye"
        self.vitesse  = 3
 
    def __degats__(self, quantité):
        self.santé -= quantité
 
    def __deplacement__(self, dt):
        pass
 
    def __update__(self, dt):
        pass
 
    def __attaquer__(self, cible, quantité):
        cible.santé -= quantité
        if cible.santé < 0:
            cible.santé = 0
 
 
# =============================================================================
# OBJET
# =============================================================================
 
class Objet:
    def __init__(self):
        self.position = Vec3(0, 0, 0)
        self.rotation = Vec3(0, 0, 0)
        self.type     = "soin"
        self.valeur   = 20
 
    def __utiliser__(self, joueur):
        if self.type == "arme":
            if set.keymap["Attaquer"]:
                pass
 
 
# =============================================================================
# AFFICHAGE  —  menu amélioré + logique de jeu
# =============================================================================
 
class Affichage(ShowBase):
    def __init__(self):
        super().__init__()
 
        # ── Fenêtre carrée ────────────────────────────────────────────────────
        props = WindowProperties()
        props.setTitle("Zombie Village")
        props.setSize(WIN_W, WIN_H)
        props.setFixedSize(True)
        self.win.requestProperties(props)
 
        self.accept("escape", self.userExit)
        self.disableMouse()
 
        # ── Entités de jeu ────────────────────────────────────────────────────
        self.joueur = Joueur(self.loader)
        self.mobs   = []
        self.objets = []
 
        # ── Musique de fond ───────────────────────────────────────────────────
        self.music_menu = self.loader.loadSfx("Son/cinematic-boom-pack-424570.mp3")
        self.music_menu.setLoop(True)
        self.music_menu.play()
 
        self._build_main_menu()
 
    # ─────────────────────────────────────────────────────────────────────────
    # Menu principal
    # ─────────────────────────────────────────────────────────────────────────
 
    def _build_main_menu(self):
        self.background = OnscreenImage(
            image='Image/fond2.png',
            parent=self.render2d,
            pos=(0, 0, 0),
            scale=(WIN_W / WIN_H, 1, 1),
        )
        self.background.setTransparency(TransparencyAttrib.MAlpha)
 
        self.menu_principal = DirectFrame(
            frameColor=(0, 0, 0, 0.55),
            frameSize=(-0.55, 0.55, -0.55, 0.75),
            pos=(0, 0, 0),
        )
 
        self.titre = OnscreenText(
            text="Zombie Village",
            parent=self.menu_principal,
            pos=(0, 0.50),
            scale=0.14,
            fg=(1, 0.15, 0.15, 1),
            shadow=(0, 0, 0, 0.9),
            shadowOffset=(0.004, 0.004),
            align=TextNode.ACenter,
        )
 
        self.bouton_jouer = DirectButton(
            text="Jouer",
            parent=self.menu_principal,
            scale=0.10,
            pos=(0, 0, 0.15),
            command=self.lancer_jeu,
            **self._btn_style(),
        )
 
        self.bouton_option = DirectButton(
            text="Options",
            parent=self.menu_principal,
            scale=0.10,
            pos=(0, 0, -0.05),
            command=self.option,
            **self._btn_style(),
        )
 
        self.bouton_quitter = DirectButton(
            text="Quitter",
            parent=self.menu_principal,
            scale=0.10,
            pos=(0, 0, -0.25),
            command=self.userExit,
            **self._btn_style(quit_btn=True),
        )
 
        """self.texte_version = OnscreenText(
            text="VERSION 1.0",
            parent=self.render2d,
            pos=(WIN_W / WIN_H - 0.04, -0.93),
            scale=0.055,
            fg=(1, 1, 1, 0.85),
            shadow=(0, 0, 0, 0.8),
            shadowOffset=(0.004, 0.004),
            align=TextNode.ARight,
        )"""
 
    # ─────────────────────────────────────────────────────────────────────────
    # Style partagé des boutons
    # ─────────────────────────────────────────────────────────────────────────
 
    def _btn_style(self, quit_btn=False):
        normal = (0.55, 0.05, 0.05, 0.85) if quit_btn else (0.08, 0.06, 0.06, 0.85)
        return dict(
            frameSize=(-3.5, 3.5, -0.65, 0.95),
            frameColor=normal,
            text_fg=(1.0, 0.88, 0.80, 1.0),
            text_shadow=(0, 0, 0, 0.9),
            text_shadowOffset=(0.04, 0.04),
            relief=1,
            rolloverSound=None,
            clickSound=None,
        )
 
    # ─────────────────────────────────────────────────────────────────────────
    # Boucle de mise à jour (active uniquement en jeu)
    # ─────────────────────────────────────────────────────────────────────────
 
    def update(self, task):
        self.joueur.update_joueur(task)
        return task.cont
 
    # ─────────────────────────────────────────────────────────────────────────
    # Actions
    # ─────────────────────────────────────────────────────────────────────────
 
    def lancer_jeu(self):
        self.menu_principal.hide()
        self.background.hide()
        self.music_menu.stop()

        props = WindowProperties()
        props.setSize(1280, 720)
        props.setFixedSize(False)
        self.win.requestProperties(props)

        # Map
        self.lobby = self.loader.loadModel("lobby_jeu.glb")
        self.lobby.reparentTo(self.render)
        self.lobby.setScale(6)
        self.lobby.setPos(0, 0, 0)        

        # Joueur et caméra
        self.joueur.model.reparentTo(self.render)
        self.joueur.model.setPos(0, -20, 0)
        self.camera.reparentTo(self.joueur.model)
        self.camera.setPos(0, 0, 1.6)
        self.camera.setHpr(0, 0, 0)
        alight = AmbientLight("alight")
        alight.setColor((0.8, 0.8, 0.8, 1))  
        alnp = self.render.attachNewNode(alight)
        self.render.setLight(alnp)

        self.taskMgr.add(self.update, "update")
 
    def option(self):
        self.menu_principal.hide()
        self.background.hide()
        #self.texte_version.hide()
 
        self.bg_option = OnscreenImage(
            image='Image/fond2.png',
            parent=self.render2d,
            pos=(0, 0, 0),
            scale=(WIN_W / WIN_H, 1, 1),
        )
        self.bg_option.setTransparency(TransparencyAttrib.MAlpha)
 
        self.menu_option = DirectFrame(
            frameColor=(0, 0, 0, 0.55),
            frameSize=(-0.55, 0.55, -0.55, 0.75),
            pos=(0, 0, 0),
        )
 
        OnscreenText(
            text="Options",
            parent=self.menu_option,
            pos=(0, 0.50),
            scale=0.14,
            fg=(1, 0.15, 0.15, 1),
            shadow=(0, 0, 0, 0.9),
            shadowOffset=(0.004, 0.004),
            align=TextNode.ACenter,
        )
 
        # self.bouton_commande = DirectButton(text="Commandes", ...)  # décommenter si besoin
 
        self.bouton_retour = DirectButton(
            text="Retour",
            parent=self.menu_option,
            scale=0.10,
            pos=(0, 0, -0.30),
            command=self.retour_menu,
            **self._btn_style(),
        )
 
    def retour_menu(self):
        self.menu_option.hide()
        self.bg_option.hide()
        self.menu_principal.show()
        self.background.show()
        #self.texte_version.show()
 
 
# =============================================================================
app = Affichage()
app.run()