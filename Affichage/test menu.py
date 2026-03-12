from direct.gui.DirectGui import DirectFrame, DirectButton, DirectLabel, OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import TextNode, WindowProperties, TransparencyAttrib

# dimensions de la fenêtre 
WIN_W, WIN_H = 900, 900   

class Affichage(ShowBase):
    def __init__(self):
        super().__init__() 
        props = WindowProperties()
        props.setTitle("Zombie Village")
        props.setSize(WIN_W, WIN_H)
        props.setFixedSize(True)          
        self.win.requestProperties(props)
        self.accept("escape", self.userExit)
        self.disableMouse()
        # Musique de fond 
        self.music_menu = self.loader.loadSfx("../Son/cinematic-boom-pack-424570.mp3")
        self.music_menu.setLoop(True)
        self.music_menu.play()
        self._build_main_menu()

    # ─────────────────────────────────────────────────────────────────────────
    # menu principal
    # ─────────────────────────────────────────────────────────────────────────

    def _build_main_menu(self):
        self.background = OnscreenImage(
            image='../Image/fond2.png',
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
            text="▶  Jouer",
            parent=self.menu_principal,
            scale=0.10,
            pos=(0, 0, 0.15),
            command=self.lancer_jeu,
            **self._btn_style(),
        )
        self.bouton_option = DirectButton(
            text="⚙  Options",
            parent=self.menu_principal,
            scale=0.10,
            pos=(0, 0, -0.05),
            command=self.option,
            **self._btn_style(),
        )
        self.bouton_quitter = DirectButton(
            text="✖  Quitter",
            parent=self.menu_principal,
            scale=0.10,
            pos=(0, 0, -0.25),
            command=self.userExit,
            **self._btn_style(quit_btn=True),
        )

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
    # Actions
    # ─────────────────────────────────────────────────────────────────────────

    def lancer_jeu(self):
        print("Le jeu commence !")
        self.menu_principal.hide()
        self.background.hide()
        #self.texte_version.hide()
        self.music_menu.stop()

        Mynode = self.loader.loadModel("../lobby_jeu.glb")
        Mynode.reparentTo(self.render)

    def option(self):
        self.menu_principal.hide()
        self.background.hide()
        self.texte_version.hide()

        
        self.bg_option = OnscreenImage(
            image='../Image/fond2.png',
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

        self.bouton_retour = DirectButton(
            text="↩  Retour",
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
        self.texte_version.show()


app = Affichage()
app.run()