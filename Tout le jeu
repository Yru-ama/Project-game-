from direct.showbase.ShowBase import ShowBase
from panda3d.core import Vec3
from panda3d.core import ClockObject
from direct.task import Task   
from direct.showbase.DirectObject import DirectObject
from direct.showbase.ShowBaseGlobal import globalClock  
from panda3d.core import AmbientLight, DirectionalLight


from direct.gui.DirectGui import DirectFrame, DirectButton, DirectLabel, OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenImage import OnscreenImage
from panda3d.core import TextNode


 

class Joueur(DirectObject):
    def __init__(self,loader_du_jeu):
        #position et orientation de l'utilisateur
        self.position = Vec3(0,0,0)
        self.rotation = Vec3(0,0,0) #orientation du joeur(x,y,z)#

        #modelisation du joueur
        #self.model = loader_du_jeu.loadModel("character-b.glb") #charger le model du joueur
        self.model = loader_du_jeu.loadModel("models/smiley")
        #deplacement et mouvement
        self.vitesse = 5        #vitesse initiale
        self.direction= Vec3(0,1,0) #orientation initiale du perso #
        self.acceleration= Vec3(0,0,0)

        #options du saut
        self.saut= False
        self.vitesse_verticale = 0
        

        
        #profil du joueur
        self.santé = 100
        self.nom = ""
       
        super().__init__()
        self.keymap = {
        "avancer": False,
        "reculer": False,
        "gauche": False,
        "droit": False,
        "sauter": False,
        "attaquer": False,
        "utiliser": False,
        }
        
        #commandes de deplacement
        self.accept("fleche_haut", self.set_key, ["avancer", True]) #fleche haut pour avancer
        self.accept("fleche_haut-up", self.set_key, ["avancer", False]) #fleche haut relachée
        self.accept("fleche_bas", self.set_key, ["reculer", True])   
        self.accept("fleche_bas-up", self.set_key, ["reculer", False])
        self.accept("fleche_gauche", self.set_key, ["gauche", True])
        self.accept("fleche_gauche-up", self.set_key, ["gauche", False])
        self.accept("fleche_droite", self.set_key, ["droit", True])
        self.accept("fleche_droite-up", self.set_key, ["droit", False])
        self.accept("espace", self.set_key, ["sauter", True])
        self.accept("espace-up", self.set_key, ["sauter", False])

    def set_key(self, key, value):
        self.keymap[key] = value 
    
    #equation pour le deplacement 
    def deplacement(self,direction,dt):
        if self.keymap["avancer"]:
            self.acceleration.x= self.vitesse * dt
        if self.keymap["reculer"]:
            self.acceleration.x= -self.vitesse * dt
        if self.keymap["gauche"]:
            self.acceleration.y= -self.vitesse * dt
        if self.keymap["droit"]:
            self.acceleration.y=  self.vitesse * dt
        self.position += self.acceleration
        
    #capacité de sauter   
    def sauter(self):
        pass

    #point de vue du joueur
    def tourner(self,x,y):
        #Joueur.setH(Joueur.getH() - mouse_dx * self.mouse_sensitivity)
        self.rotation.y +=y
        self.camera.setHpr(self.rotation)
    
    def interagir(self):
        self.accept("mouse1", self.set_key, ["attaquer", True])
        self.accept("mouse1-up", self.set_key, ["attaquer", False]) 
        self.accept("e", self.set_key, ["utiliser", True])
        self.accept("e-up", self.set_key, ["utiliser", False])

    def update_joueur(self,task):
        dt = globalClock.getDt()
        self.deplacement(self.direction,dt)
        self.sauter()
        return task.cont
        
        
class MOB:
    def __init__(self):
          #position et orientation du mob
          self.position = Vec3(0,0,0)
          self.rotation = Vec3(0,0,0)

          #profil
          self.santé=100
          self.nom="abdoulaye"
          self.vitesse=3
    def __degats__(self,quantité):
        self.sante -= quantité
    
    def __deplacement__(self,dt):
        pass
         
    def __update__(self,dt):#mets les trucs que tu veux mettre a jour en continue 
        pass
    
    def __attaquer__(self, cible, quantité):
        cible.santé -= quantité
        if cible.santé <0:
            cible.santé = 0

class Objet:
    def __init__(self):
          self.position = Vec3(0,0,0)
          self.rotation = Vec3(0,0,0)
          self.type="soin" #type d'objet (soin, arme, etc)
          self.valeur=20   #valeur de l'objet (quantité de soin, puissance de l'arme, etc)
          
    def __utiliser__(self, joueur):
          if self.type=="arme":
              if set.keymap["Attaquer"]:
                    pass  #logique d'attaque avec l'arme  

class Affichage(ShowBase):
    def __init__(self):
        super().__init__()
        
        self.disableMouse()
        self.joueur = Joueur(self.loader)
        self.mobs = []
        self.objets = []
        self.taskMgr.add(self.update, "update")

        self.accept("escape", self.userExit)

        self.music_menu=self.loader.loadSfx("Son/cinematic-boom-pack-424570.mp3")
        self.music_menu.setLoop(True)
        self.music_menu.play()

        self.menu_principal = DirectFrame(frameColor=(0, 0, 0, 0.5),
                                          frameSize=(-0.6, 0.6, -0.6, 0.8),
                                          pos=(0, 0, 0))
        
        self.background = OnscreenImage(image='Image/fond2.png', parent=self.render2d,
                                        pos=(0, 0, 0),scale=(1.77, 1, 1))

        self.titre = OnscreenText(text="Zombie Village",parent=self.menu_principal,
                                  pos=(0, 0.5), scale=0.15,fg=(1, 1, 1, 1))
        
        self.bouton_jouer = DirectButton(text="jouer",parent=self.menu_principal,
                                     scale=0.1,pos=(0, 0, 0.1),command=self.lancer_jeu)
        self.bouton_option = DirectButton(text="Options",parent=self.menu_principal,
                                      scale=0.1,pos=(0, 0, -0.1),command=self.option)
        
        self.disableMouse()
    
    def update(self, task):
        self.joueur.update_joueur(task)
        return task.cont
    
    def lancer_jeu(self):

        print("Le jeu commence!")
        #chargement de la map et des autres modeles du jeu
        self.lobby = self.loader.loadModel("lobby_jeu.glb")
        self.lobby.reparentTo(self.render)
        self.cam.setPos(0, 30,-40 )
        
        self.lobby.setScale(6)
        #chargement du joueur
        self.joueur.model.reparentTo(self.render)
        self.joueur.model.setPos(0, 0, 1)
        self.camera.reparentTo(self.joueur.model)
        self.camera.setPos(0, 0, 1.6) #cale la camera a la hauteur des yeux#
        self.camera_pitch=0
        self.mouse_sensitivity = 0.2 #changer la sensi#
        self.center_mouse()
        self.camera.setHpr(0, 0, 0)
    

        alight = AmbientLight('alight')
        alight.setColor((0.5, 0.5, 0.5, 1))
        alnp = self.render.attachNewNode(alight)
        self.render.setLight(alnp)

        self.menu_principal.hide()
        self.background.hide()
        self.music_menu.stop()

    
    
    
    def option(self):
        self.menu_principal.hide()
        self.background.hide()
        self.background = OnscreenImage(image='Image/fond2.png', parent=self.render2d,
                                        pos=(0, 0, 0),scale=(1.77, 1, 1))
        
        self.menu_option = DirectFrame(frameColor=(0, 0, 0, 0.5),
                                       frameSize=(-0.6, 0.6, -0.6, 0.8),
                                       pos=(0, 0, 0))
        self.titre_option = OnscreenText(text="Options", parent=self.menu_option,
                                         pos=(0, 0.5), scale=0.15, fg=(1, 1, 1, 1))
        #self.bouton_commande = DirectButton(text="Commandes", parent=self.menu_option,
                                        #scale=0.1, pos=(0, 0, 0.1), command=self.commandes)
        self.bouton_retour = DirectButton(text="Retour", parent=self.menu_option,
                                        scale=0.1, pos=(0, 0, -0.3), command=self.retour_menu)
    def retour_menu(self):
        self.menu_option.hide()
        self.menu_principal.show()
        self.background.show()
    
    



app = Affichage()
app.run()