import os
import json
import select
import math
import random
import time
from panda3d.core import (
    Filename, AmbientLight, DirectionalLight,
    CollisionTraverser, CollisionNode, CollisionHandlerQueue,
    CollisionRay, CollisionSphere, CollisionHandlerPusher,
    BitMask32, TextNode, WindowProperties, Point3, CollisionSegment,
    CardMaker,NodePath,Fog, AntialiasAttrib
)
from direct.gui.DirectGui import DirectButton, DirectFrame, OnscreenText,DirectWaitBar
from direct.showbase.ShowBaseGlobal import globalClock
from direct.actor.Actor import Actor
from panda3d.core import BillboardEffect


HUD_VERT  = (0.15, 0.90, 0.25, 1.0)
HUD_JAUNE = (1.00, 0.80, 0.10, 1.0)
HUD_ROUGE = (0.90, 0.10, 0.10, 1.0)
HUD_BLANC = (1.00, 1.00, 1.00, 1.0)
HUD_GRIS  = (0.65, 0.65, 0.65, 1.0)
HUD_CYAN  = (0.10, 0.85, 0.95, 1.0)

# ─────────────────────────────────────────────────────────────────────────────
# Définition des maps disponibles
# Ajoutez autant d'entrées que souhaité.
# "chemin_rel" est relatif au dossier PARENT du dossier contenant monde.py.
# "spawn" : position (x, y, z) d'apparition sur cette map.
# "scale"  : échelle appliquée au modèle GLB (0 = pas de setScale).
# "touche_num" : touche du pavé numérique (NumLock activé requis).
# ─────────────────────────────────────────────────────────────────────────────
MAPS = [
    {
        "nom":        "Lobby",
        "chemin_rel": "Lobby.glb",
        "spawn":      (0.0, 0.0, 10.0),
        "scale":      3.0,           
        "touche_num": "1",
    },
    {
        "nom":        "niveau1",
        "chemin_rel": "low_poly_forest_1.glb",
        "spawn":      (0.0, 0.0, 10.0),
        "scale":      3.0,
        "touche_num": "2",
    },
]


def _charger_modele_avec_fallback(loader, chemin_principal, fallback="models/smiley"):
    """
    Tente de charger chemin_principal.
    Si le chargement échoue, charge le modèle de remplacement.
    Retourne (modele, est_fallback:bool).
    """
    try:
        model = loader.loadModel(chemin_principal)
        if model and not model.isEmpty():
            print(f"[OK] Modele charge : {chemin_principal}")
            return model, False
        print(f"[WARN] Modele vide chargé : {chemin_principal}")
    except Exception as e:
        print(f"[WARN] Impossible de charger {chemin_principal} : {e}")

    print(f"[FALLBACK] Utilisation du modele de remplacement : {fallback}")
    model = loader.loadModel(fallback)
    return model, True

class Zombie:
    def __init__(self,app,chemin,chemin_animation,x,y,z,cTrav,sol_handler):
        self.pv = 100
        self.est_anime = False
        try:
            self.model = Actor(chemin,{"neutre": chemin_animation,
                                       "zombie_walk-a": chemin_animation,
                                       "poing": chemin_animation})
            self.model.loop("neutre")
            self.est_anim = True
            print(f"[OK] Acteur zombie chargé : {chemin}")
        except Exception as e:
            print(f"[WARN] Impossible de charger l'acteur zombie : {e}")
            self.model = app.loader.loadModel("models/smiley")
        self.model.reparentTo(app.render)
        self.model.setPos(x, y, z)
        self.model.setScale(0.5)
        # Fond gris
        cm_fond = CardMaker("barre_fond")
        cm_fond.setFrame(-0.5, 0.5, -0.05, 0.05)
        self.barre_fond = app.render.attachNewNode(cm_fond.generate())
        self.barre_fond.setColor(0.2, 0.2, 0.2, 1)
        self.barre_fond.setBillboardPointEye()

        # Barre verte
        cm = CardMaker("barre_vie")
        cm.setFrame(-0.5, 0.5, -0.05, 0.05)
        self.barre_vie_node = app.render.attachNewNode(cm.generate())
        self.barre_vie_node.setColor(0.2, 0.8, 0.2, 1)
        self.barre_vie_node.setBillboardPointEye()

        self._update_barre_vie()
        # ── Collision sol ─────────────────────────────────────────────
        ray_node = CollisionNode("zombie_sol_ray")
        ray_node.addSolid(CollisionRay(0, 0, 2, 0, 0, -1))
        ray_node.setFromCollideMask(BitMask32.bit(1))
        ray_node.setIntoCollideMask(BitMask32.allOff())
        self.sol_ray_np = self.model.attachNewNode(ray_node)
        cTrav.addCollider(self.sol_ray_np, sol_handler)

    
    
    def suivre_joueur(self, monde_jeu, vitesse, dt):
        pos_zombie = self.model.getPos()
        joueur_pos = monde_jeu.joueur.getPos() 
        direction = joueur_pos - pos_zombie
        direction.z = 0
        distance = direction.length()
        if distance > 1.5:  
            direction.normalize()
            self.model.setPos(pos_zombie + direction * vitesse * dt)
            angle = math.degrees(math.atan2(-direction.x, direction.y))
            self.model.setH(angle)
            if self.est_anime and self.model.getCurrentAnim() != "zombie_walk-a":
                self.model.loop("zombie_walk-a")
        else:
            if self.est_anime and self.model.getCurrentAnim() != "neutre":
                self.model.loop("neutre")
            self._attaquer_joueur(monde_jeu)
        self._update_barre_vie()

    def _attaquer_joueur(self, monde_jeu):
        maintenant = time.time()
        if not hasattr(self, "_dernier_attak"):
            self._dernier_attak = 0
        if maintenant - self._dernier_attak >= 1.0:  
            self._dernier_attak = maintenant
            degats = 10
            monde_jeu.sante = max(0, monde_jeu.sante - degats)
            print(f"[ZOMBIE] Aïe ! Le joueur perd {degats} PV. Reste: {monde_jeu.sante}")
            return True 
        return False
    
    def _update_barre_vie(self):
        pos = self.model.getPos()
       
        self.barre_fond.setPos(pos.x, pos.y- 0.01, pos.z + 2)
        self.barre_vie_node.setPos(pos.x, pos.y, pos.z + 2)
        ratio = self.pv / 100.0
        self.barre_vie_node.setScale(ratio, 1, 1)

    def prendre_degats(self, degats):
        self.pv -= degats
        self._update_barre_vie()
        print(f"[ZOMBIE] Zombie a pris {degats} dégâts, PV restants : {self.pv}")
        return self.pv <= 0  # Retourne True si le zombie est mort
    def mourir(self):
        print("[ZOMBIE] Zombie est mort.")
        self.model.cleanup()
        self.model.removeNode()
        self.barre_fond.removeNode()
        self.barre_vie_node.removeNode()

class MondeJeu:
    def __init__(self, app, client_socket, joueur_id):
        self.app                   = app
        self.client_socket         = client_socket
        self.mon_id                = str(joueur_id)
        self.autres_joueurs_models = {}
        self.autres_joueurs_maps   = {}
        self.zombies_models        = {}
        self.zombies_targets       = {}
        self.liste_zombies = []   
        self._recv_buffer          = ""
        self._connecte             = True

        # ── Multi-maps ────────────────────────────────────────────────────────
        self.map_actuelle_idx     = 0     
        self.map_node             = None  
        self._transition_en_cours = False
        self.musique_lobby = self.app.loader.loadMusic("../Son/son_lobby.wav")
        self.musique_lobby.setLoop(True)
        self.musique_lobby.setVolume(0.05)
        self.musique_lobby.play()

        self.sante   = 100
        self.mort     = False
        self.vitesse = 5.0
        self.direction = {"avant": False, "arriere": False,
                          "gauche": False, "droite": False}
        self.interaction = False
        self.yaw   = 0.0
        self.pitch = -10.0
        self.mouse_sensibilite = 40.0
        self._souris_capturee  = False
        self._souris_last_x = 0.0
        self._souris_last_y = 0.0
        
        # Paramètres Caméra TPS
        self.camera_dist = 6.0
        self.camera_dist_cible = 6.0
        self.CAMERA_PIVOT_Z = 1.8
        self.CAMERA_DIST_MIN = 2.0
        self.CAMERA_DIST_MAX = 10.0
        self.camera_pos_lissee = None
        self.app.setFrameRateMeter(True)
        self.app.setBackgroundColor(0.53, 0.81, 0.98, 1.0)
        fog = Fog("brouillard")
        fog.setColor(0.7, 0.8, 0.9)
        fog.setExpDensity(0.008)
        self.app.render.setFog(fog)
    
        self._capturer_souris()

        # ── Chemins ───────────────────────────────────────────────────────────
        dossier_actuel = os.path.dirname(os.path.abspath(__file__))
        self._dossier_parent = os.path.dirname(dossier_actuel)

        chemin_carte      = Filename.fromOsSpecific(os.path.join(dossier_actuel, "../low_poly_forest_1.glb"))
        self.chemin_perso = Filename.fromOsSpecific(os.path.join(dossier_actuel, "../animations.glb"))
        self.chemin_zombie = Filename.fromOsSpecific(os.path.join(dossier_actuel, "../zombie1.glb"))

        # ── Map ───────────────────────────────────────────────────────────────
        map_fallback = self._charger_map(0, repositionner=False)
        self.map_node.clearTexture()
        if map_fallback:
            self.map_node.setScale(3.0)
        self.map_node.clearTexture()
        self.map_node.reparentTo(self.app.render)
        self.map_node.setScale(3.0)
        self.map_node.setPos(0, 0, 0)
        self.map_node.setCollideMask(BitMask32.bit(1))
        if map_fallback:
            self.map_node.setScale(2)
            print("[INFO] Map de remplacement chargee (environment).")

        # ── Joueur ────────────────────────────────────────────────────
        try:
            self.joueur = Actor(self.chemin_perso)
            perso_fallback = False
            self.chemin_perso_fallback = None
            print(f"[OK] Acteur chargé : {self.chemin_perso}")
        except Exception as e:
            print(f"[WARN] Impossible de charger l'acteur : {e}")
            self.joueur = self.app.loader.loadModel("models/smiley")
            perso_fallback = True
            self.chemin_perso_fallback = "models/smiley"

        self.joueur.reparentTo(self.app.render)
        sx, sy, sz = MAPS[0]["spawn"]
        self.joueur.setPos(sx, sy, sz)
        self.joueur.setScale(0.5)
        self.joueur.setCollideMask(BitMask32.bit(2))

        if not perso_fallback:
            self.joueur.loop("neutre")
        
        
        # ── Collisions ────────────────────────────────────────────────────────
        self._init_collisions()
        self.zombie_cTrav = CollisionTraverser()
        self.zombie_sol_handler = CollisionHandlerQueue()
        self._zombie_sol_counter = 0

        
        self.niveau = 1
        if self.map_actuelle_idx !=0:
            self._spawn_vague(nombre=self.niveau*3)
        # ── Caméra TPS ────────────────────────────────────────────────────────
        self.app.camera.reparentTo(self.app.render)
        self._update_camera()
        #z= self._spawner_zombie(-13.17,-16.07, 12.0)
        #self.zombies.append(z)

        # ── Lumières ──────────────────────────────────────────────────────────
        alight = AmbientLight("ambiant")
        alight.setColor((0.4, 0.4, 0.55, 1))
        self.app.render.setLight(self.app.render.attachNewNode(alight))
        self.app.render.setAntialias(AntialiasAttrib.MAuto)
        dlight = DirectionalLight("directionnel")
        dlight.setColor((1.0, 0.95, 0.8, 1))
        dlnp = self.app.render.attachNewNode(dlight)
        dlnp.setHpr(45, -60, 0)
        self.app.render.setLight(dlnp)

        # ── HUD ───────────────────────────────────────────────────────────────
        self._build_hud(perso_fallback, map_fallback)

        # ── Touches ───────────────────────────────────────────────────────────
        self.app.accept("z",      self.set_dir, ["avant",   True])
        self.app.accept("z-up",   self.set_dir, ["avant",   False])
        self.app.accept("s",      self.set_dir, ["arriere", True])
        self.app.accept("s-up",   self.set_dir, ["arriere", False])
        self.app.accept("q",      self.set_dir, ["gauche",  True])
        self.app.accept("q-up",   self.set_dir, ["gauche",  False])
        self.app.accept("d",      self.set_dir, ["droite",  True])
        self.app.accept("d-up",   self.set_dir, ["droite",  False])
        self.app.accept("space",  self._anim_saut)
        self.app.accept("e",      self._anim_poing)
        self.app.accept("mouse1", self._attaquer)
        self.app.accept("escape", self._toggle_souris)
        self.app.accept("enter",self._set_interaction,[True])
        self.app.accept("enter-up",self._set_interaction,[False])

        # ── Touches : zoom caméra (molette) ───────────────────────────────────
        self.app.accept("wheel_up",   self._zoom_avant)
        self.app.accept("wheel_down", self._zoom_arriere)

        # ── Touches : changement de map (pavé numérique) ─────────────────────
        for idx, info_map in enumerate(MAPS):
            self.app.accept(info_map["touche_num"], self._demander_changement_map, [idx])

        # ── Tasks ─────────────────────────────────────────────────────────────
        self.app.taskMgr.add(self.mouvement_joueur, "mouvement_joueur")
        self.app.taskMgr.doMethodLater(0.033, self.update_reseau, "update_reseau")
        self.app.taskMgr.doMethodLater(0.1, self._update_hud_task, "update_hud")
        self.app.taskMgr.add(self.interpolation_zombies, "interpolation_zombies")
        self.app.taskMgr.add(self.update_zombies, "update_zombies")

        # ── Zombies ─────────────────────────────────────────────────────────
        self.spawn_zombie(5, 5, 0)
        self.spawn_zombie(-8, 10, 0)
        self.spawn_zombie(0, -10, 0)

        print(f"[JEU] Joueur #{self.mon_id} prêt  |  ZQSD = déplacer  |  Molette = zoom  |  Échap = libérer souris  |  clique gauche = attaquer")
        raccourcis = "  |  ".join(f"{m['touche_num']} = {m['nom']}" for m in MAPS)
        print(f"[JEU] Maps : {raccourcis}")

    # =========================================================================
    # ANIMATIONS
    # =========================================================================

    def _set_interaction(self, etat):
        self.interaction = etat
    
    def _anim_saut(self):
        if hasattr(self.joueur, "play"):
            self.joueur.play("saut")

    def _anim_poing(self):
        if hasattr(self.joueur, "play"):
            self.joueur.play("poing")
    
    def _anim_tir(self):
        if hasattr(self.joueur, "play"):
            self.joueur.play("tir")
    def _spawn_vague(self, nombre=5,rayon=20):
         for _ in range(nombre):
             x=random.uniform(-rayon, rayon)
             y=random.uniform(-rayon, rayon)
             self.zombies.append(self._spawner_zombie(x, y, 20.0))
   
    def _spawner_zombie(self, x, y, z):
        return Zombie(self.app, self.chemin_zombie,self.chemin_perso, x, y, z,self.zombie_cTrav,self.zombie_sol_handler) 
    

    def _attaquer(self):
        if hasattr(self.joueur,"play"):
            self.joueur.play("poing")
        pj = self.joueur.getPos()
        for zombie in self.liste_zombies:
            pos_zombie=zombie.model.getPos()
            distance = (pj - pos_zombie).length()
            if distance < 3.0:  # Portée d'attaque
                dx= pos_zombie.x - pj.x
                dy= pos_zombie.y - pj.y
                angle_vers_zombie = math.degrees(math.atan2(dy, dx))
                angle_diff = abs((self.yaw-angle_vers_zombie + 180) % 360 - 180)    
                if angle_diff < 90:  # Champ de vision de 120° (60° de chaque côté)
                    degats = 25
                    if zombie.prendre_degats(degats):
                        zombie.mourir()
                        self.liste_zombies.remove(zombie)
                        break  # Attaque un seul zombie à la fois
            else:
                print(f"[ATTAQUE] Zombie à {distance:.2f} unités - hors de portée.")
    # =========================================================================
    # MAPS
    # =========================================================================

    def _chemin_map(self, idx):
        """Retourne un Filename Panda3D pour la map d'indice idx."""
        return Filename.fromOsSpecific(
            os.path.join(self._dossier_parent, MAPS[idx]["chemin_rel"])
        )

    def _charger_map(self, idx, repositionner=True):
        """
        Charge la map d'indice idx, décharge l'ancienne si présente.
        Repositionne le joueur au spawn si repositionner=True.
        Retourne True si un fallback a été utilisé, False sinon.
        """
        if self.map_node is not None:
            self.map_node.removeNode()
            self.map_node = None

        info = MAPS[idx]
        chemin = self._chemin_map(idx)

        self.map_node, map_fallback = _charger_modele_avec_fallback(
            self.app.loader, chemin, "models/environment"
        )
        self.map_node.setPos(0, 0, 0)
        self.map_node.reparentTo(self.app.render)
        self.map_node.setCollideMask(BitMask32.bit(1))

        if map_fallback:
            self.map_node.setScale(2)
        elif info["scale"]:
            self.map_node.setScale(info["scale"])

        self.map_actuelle_idx = idx

        if repositionner:
            sx, sy, sz = info["spawn"]
            self.joueur.setPos(sx, sy, sz)
            self.camera_pos_lissee = None  

        print(f"[MAP] «{info['nom']}» chargée (index {idx})"
              + (" [FALLBACK]" if map_fallback else ""))
        return map_fallback

    def _demander_changement_map(self, idx):
        """Appelée par les touches du pavé numérique."""
        if idx == self.map_actuelle_idx or self._transition_en_cours:
            return
        if idx < 0 or idx >= len(MAPS):
            return
        self._transition_en_cours = True
        self._afficher_notif(f"Chargement de {MAPS[idx]['nom']}...", couleur=HUD_CYAN)
        self.app.taskMgr.doMethodLater(
            0.05, lambda t: self._executer_changement_map(t, idx), "changer_map"
        )

    def _executer_changement_map(self, task, idx):
        """Task différée : effectue le vrai changement de map."""
        map_fallback = self._charger_map(idx, repositionner=True)
        nom_map = MAPS[idx]["nom"]

        if idx != 0:
                self._spawn_vague(nombre=self.niveau*3)
        if idx == 0:
            self.musique_lobby = self.app.loader.loadMusic("../Son/son_lobby.wav")
            self.musique_lobby.setLoop(True)
            self.musique_lobby.setVolume(0.5)
            self.musique_lobby.play()
        else:
            if hasattr(self, "musique_lobby"):
                self.musique_lobby.stop()

        self._actualiser_visibilite_autres_joueurs()
        if hasattr(self, "hud_map_nom"):
            self.hud_map_nom.setText(f"Map : {nom_map}")
        self._afficher_notif(
            f"«{nom_map}» chargée !",
            couleur=HUD_VERT if not map_fallback else HUD_JAUNE
        )
        self._transition_en_cours = False
        return task.done

    def _actualiser_visibilite_autres_joueurs(self):
        """Affiche les joueurs sur la même map, masque les autres."""
        for j_id, model in self.autres_joueurs_models.items():
            if self.autres_joueurs_maps.get(j_id, 0) == self.map_actuelle_idx:
                model.show()
            else:
                model.hide()

    def _afficher_notif(self, texte, couleur=HUD_BLANC):
        """Affiche un message temporaire au centre de l'écran (3 s)."""
        self.hud_notif.setText(texte)
        self.hud_notif.setFg(couleur)
        self.hud_notif.show()
        self.app.taskMgr.remove("masquer_notif_map")
        self.app.taskMgr.doMethodLater(
            3.0, lambda t: (self.hud_notif.hide(), t.done)[1], "masquer_notif_map"
        )

    # =========================================================================
    # ZOMBIES
    # =========================================================================

    def spawn_zombie(self, x, y, z):
        # Remplace les chemins par ceux de tes vrais fichiers .glb
        chemin_modele = "../zombie1.glb"
        chemin_anim = "../animations.glb" 
        nouveau_zombie = Zombie(
            self.app, 
            chemin_modele, 
            chemin_anim, 
            x, y, z, 
            self.cTrav, 
            self.sol_handler
        )
        self.liste_zombies.append(nouveau_zombie)
        print(f"[SPAWN] Un zombie est apparu en X:{x} Y:{y}")

    def update_zombies(self, task):
        dt = globalClock.getDt()
        for zombie in self.liste_zombies:
            if zombie.pv > 0:
                zombie.suivre_joueur(self, vitesse=2.5, dt=dt)      
        return task.cont
    
    # =========================================================================
    # SOURIS
    # =========================================================================

    def _capturer_souris(self):
        props = WindowProperties()
        props.setCursorHidden(True)
        props.setMouseMode(WindowProperties.M_relative)
        self.app.win.requestProperties(props)
        self._souris_capturee = True
        self.app.accept("mouse3", self._anim_tir)
        
    def _liberer_souris(self):
        props = WindowProperties()
        props.setCursorHidden(False)
        props.setMouseMode(WindowProperties.M_absolute)
        self.app.win.requestProperties(props)
        self._souris_capturee = False

    def _toggle_souris(self):
        if self._souris_capturee:
            self._liberer_souris()
        else:
            self._capturer_souris()

    # =========================================================================
    # COLLISIONS
    # =========================================================================

    def _init_collisions(self):
        self.cTrav = CollisionTraverser()

        sphere = CollisionSphere(0, 0, 1, 0.5)
        cnode  = CollisionNode("joueur_col")
        cnode.addSolid(sphere)
        cnode.setFromCollideMask(BitMask32.bit(1))
        cnode.setIntoCollideMask(BitMask32.allOff())
        self.joueur_col = self.joueur.attachNewNode(cnode)
        self.pusher = CollisionHandlerPusher()
        self.pusher.addCollider(self.joueur_col, self.joueur)
        self.cTrav.addCollider(self.joueur_col, self.pusher)

        ray      = CollisionRay(0, 0, 2, 0, 0, -1)
        ray_node = CollisionNode("sol_ray")
        ray_node.addSolid(ray)
        ray_node.setFromCollideMask(BitMask32.bit(1))
        ray_node.setIntoCollideMask(BitMask32.allOff())
        self.sol_ray_np  = self.joueur.attachNewNode(ray_node)
        self.sol_handler = CollisionHandlerQueue()
        self.cTrav.addCollider(self.sol_ray_np, self.sol_handler)

        # — Caméra TPS : segment de collision —
        self.cTrav_cam = CollisionTraverser()
        cam_seg_node = CollisionNode("cam_seg")
        cam_seg_node.addSolid(CollisionSegment(Point3(0, 0, 0), Point3(0, 1, 0)))
        cam_seg_node.setFromCollideMask(BitMask32.bit(1))
        cam_seg_node.setIntoCollideMask(BitMask32.allOff())
        self.cam_seg_np      = self.app.render.attachNewNode(cam_seg_node)
        self.cam_seg_handler = CollisionHandlerQueue()
        self.cTrav_cam.addCollider(self.cam_seg_np, self.cam_seg_handler)

    def _test_collision_camera(self, pivot, cam_cible):
        node = self.cam_seg_np.node()
        node.clearSolids()
        node.addSolid(CollisionSegment(pivot, cam_cible))
        self.cTrav_cam.traverse(self.app.render)

        dist_max = (cam_cible - pivot).length()
        if dist_max < 0.001:
            return dist_max

        if self.cam_seg_handler.getNumEntries() > 0:
            self.cam_seg_handler.sortEntries()
            hit_pt = self.cam_seg_handler.getEntry(0).getSurfacePoint(self.app.render)
            dist_hit = (hit_pt - pivot).length()
            return max(self.CAMERA_DIST_MIN, dist_hit - 0.3)
        return dist_max
    
    # =========================================================================
    # NOUVEAU : INTERPOLATION LÉGÈRE DES ZOMBIES (Lissage visuel)
    # =========================================================================
    def interpolation_zombies(self, task):
        if not self._connecte:
            return task.done
            
        dt = globalClock.getDt()
        lerp_speed = 12.0 
        
        for z_id, target in list(self.zombies_targets.items()):
            if z_id in self.zombies_models:
                model = self.zombies_models[z_id]
                
                # Interpolation Linéaire de la position XYZ
                actuelle = model.getPos()
                nx = actuelle.x + (target["x"] - actuelle.x) * lerp_speed * dt
                ny = actuelle.y + (target["y"] - actuelle.y) * lerp_speed * dt
                nz = actuelle.z + (target["z"] - actuelle.z) * lerp_speed * dt
                model.setPos(nx, ny, nz)
                
                # Interpolation propre de la rotation (H) pour éviter les sauts de cadran (360°/0°)
                actuelle_h = model.getH()
                diff_h = target["h"] - actuelle_h
                while diff_h > 180:  diff_h -= 360
                while diff_h < -180: diff_h += 360
                model.setH(actuelle_h + diff_h * lerp_speed * dt)
                
        return task.cont

    # =========================================================================
    # CAMÉRA
    # =========================================================================

    def _zoom_avant(self):
        self.camera_dist_cible = max(self.CAMERA_DIST_MIN, self.camera_dist_cible - 1.0)

    def _zoom_arriere(self):
        self.camera_dist_cible = min(self.CAMERA_DIST_MAX, self.camera_dist_cible + 1.0)

    def _update_camera(self, dt=0):
        # Lissage du zoom
        self.camera_dist += (self.camera_dist_cible - self.camera_dist) * min(1.0, dt * 10.0)

        dist    = self.camera_dist
        yaw_r   = math.radians(self.yaw)
        pitch_r = math.radians(self.pitch)
        
        pj = self.joueur.getPos()
        pivot = Point3(pj.x, pj.y, pj.z + self.CAMERA_PIVOT_Z)

        ox = -dist * math.sin(yaw_r) * math.cos(pitch_r)
        oy = -dist * math.cos(yaw_r) * math.cos(pitch_r)
        oz =  dist * math.sin(-pitch_r) + self.CAMERA_PIVOT_Z  # Inversion pitch restaurée de monde1.py
        cam_ideale = Point3(pj.x + ox, pj.y + oy, pj.z + oz)

        # Collision caméra activée
        ##dist_safe = self._test_collision_camera(pivot, cam_ideale) if dt > 0.016 else dist
        dist_safe=dist
        if dist_safe < dist:
            ratio = dist_safe / max(dist, 0.001)
            cam_ideale = Point3(
                pj.x + ox * ratio,
                pj.y + oy * ratio,
                pj.z + oz * ratio,
            )

        if self.camera_pos_lissee is None:
            self.camera_pos_lissee = [cam_ideale.x, cam_ideale.y, cam_ideale.z]
        else:
            fac = min(1.0, dt * 15.0)
            self.camera_pos_lissee[0] += (cam_ideale.x - self.camera_pos_lissee[0]) * fac
            self.camera_pos_lissee[1] += (cam_ideale.y - self.camera_pos_lissee[1]) * fac
            self.camera_pos_lissee[2] += (cam_ideale.z - self.camera_pos_lissee[2]) * fac
        if self.camera_pos_lissee[2] < self.joueur.getZ() + 0.5:
            self.camera_pos_lissee[2] = self.joueur.getZ() + 0.5
        self.app.camera.setPos(*self.camera_pos_lissee)
        self.app.camera.lookAt(pivot)

    # =========================================================================
    # HUD
    # =========================================================================

    def _build_hud(self, perso_fallback=False, map_fallback=False):
        a2d = self.app.aspect2d

        # Barre de vie
        DirectFrame(frameColor=(0.08, 0.08, 0.08, 0.80),
                    frameSize=(0, 0.44, 0, 0.048),
                    pos=(-1.70, 0, -0.88), parent=a2d)
        self.hud_vie_barre = DirectFrame(
            frameColor=HUD_VERT,
            frameSize=(0, 0.44, 0, 0.048),
            pos=(-1.70, 0, -0.88), parent=a2d)
        self.hud_vie_texte = OnscreenText(
            text="PV  100 / 100", pos=(-1.475, -0.905),
            scale=0.040, fg=HUD_BLANC, shadow=(0,0,0,0.9),
            align=TextNode.ACenter, parent=a2d)

        OnscreenText(text=f"Joueur  #{self.mon_id}",
                     pos=(-1.68, -0.945), scale=0.036,
                     fg=HUD_GRIS, shadow=(0,0,0,0.7),
                     align=TextNode.ALeft, parent=a2d)

        self.hud_pos = OnscreenText(
            text="X: 0.0  Y: 0.0  Z: 0.0",
            pos=(1.35, -0.94), scale=0.036,
            fg=HUD_GRIS, shadow=(0,0,0,0.7),
            align=TextNode.ARight, parent=a2d)

        self.hud_joueurs = OnscreenText(
            text="Joueurs en ligne : 1",
            pos=(1.35, 0.91), scale=0.040,
            fg=HUD_JAUNE, shadow=(0,0,0,0.8),
            align=TextNode.ARight, parent=a2d)

        OnscreenText(text="+", pos=(0, 0), scale=0.055,
                     fg=(1,1,1,0.65), shadow=(0,0,0,0.5),
                     align=TextNode.ACenter, parent=a2d)

        # ── Nom de la map courante + raccourcis (haut gauche) ────────────────
        self.hud_map_nom = OnscreenText(
            text=f"Map : {MAPS[0]['nom']}",
            pos=(-1.68, 0.91), scale=0.040,
            fg=HUD_CYAN, shadow=(0,0,0,0.8),
            align=TextNode.ALeft, parent=a2d)

        raccourcis = "  ".join(f"{m['touche_num']}:{m['nom']}" for m in MAPS)
        OnscreenText(
            text=raccourcis,
            pos=(-1.68, 0.86), scale=0.030,
            fg=(0.55, 0.55, 0.55, 0.80), shadow=(0,0,0,0.5),
            align=TextNode.ALeft, parent=a2d)

        self.hud_aide = OnscreenText(
            text="ZQSD : déplacer  |  Souris : orienter  |  Molette : zoom  |  Échap : libérer curseur  |  Pavé num. : map",
            pos=(-1.68, -0.975), scale=0.028,
            fg=(1,1,1,0.80), shadow=(0,0,0,0.6),
            align=TextNode.ALeft, parent=a2d)
        self.app.taskMgr.doMethodLater(
            7.0, lambda t: (self.hud_aide.hide(), t.done)[1], "cacher_aide")

        self.hud_notif = OnscreenText(
            text=f"Connecté en tant que Joueur #{self.mon_id}",
            pos=(0, 0.65), scale=0.055,
            fg=HUD_VERT, shadow=(0,0,0,0.9),
            align=TextNode.ACenter, parent=a2d,
            mayChange=True)
        self.app.taskMgr.doMethodLater(
            4.0, lambda t: (self.hud_notif.hide(), t.done)[1], "cacher_notif")

        warnings = []
        if perso_fallback:
            warnings.append("animations.glb introuvable - fallback utilisé")
        if map_fallback:
            warnings.append("niveau.glb introuvable - map de remplacement utilisée")

        if warnings:
            self.hud_warn = OnscreenText(
                text="[ASSETS MANQUANTS]\n" + "\n".join(warnings),
                pos=(0, -0.60), scale=0.042,
                fg=(1, 0.5, 0.1, 1), shadow=(0,0,0,0.9),
                align=TextNode.ACenter, parent=a2d)
            self.app.taskMgr.doMethodLater(
                8.0, lambda t: (self.hud_warn.hide(), t.done)[1], "cacher_warn")

    def _update_hud_task(self, task):
        ratio = max(0.0, self.sante / 100.0)
        self.hud_vie_barre["frameSize"] = (0, 0.44 * ratio, 0, 0.048)
        couleur = HUD_VERT if ratio > 0.5 else (HUD_JAUNE if ratio > 0.25 else HUD_ROUGE)
        self.hud_vie_barre["frameColor"] = couleur
        self.hud_vie_texte.setText(f"PV  {self.sante} / 100")
        x, y, z = self.joueur.getX(), self.joueur.getY(), self.joueur.getZ()
        self.hud_pos.setText(f"X: {x:.1f}  Y: {y:.1f}  Z: {z:.1f}")
        total_meme_map = sum(
            1 for j_id in self.autres_joueurs_models
            if self.autres_joueurs_maps.get(j_id, 0) == self.map_actuelle_idx
        )
        self.hud_joueurs.setText(f"Joueurs sur cette map : {1 + total_meme_map}")
        return task.cont
        total = 1 + len(self.autres_joueurs_models)
        self.hud_joueurs.setText(f"Joueurs sur cette map : {1 + total_meme_map}")
        return task.again

    # =========================================================================
    # DÉPLACEMENT
    # =========================================================================

    def set_dir(self, cle, etat):
        self.direction[cle] = etat

    def mouvement_joueur(self, task):
        dt = globalClock.getDt()

        if self._souris_capturee and self.app.mouseWatcherNode.hasMouse():
            mx = self.app.mouseWatcherNode.getMouseX()
            my = self.app.mouseWatcherNode.getMouseY()
            dx = mx - self._souris_last_x
            dy = my - self._souris_last_y
            self.yaw   += dx * self.mouse_sensibilite
            self.pitch  = max(-70.0, min(30.0, self.pitch - dy * self.mouse_sensibilite))
            
            self.app.win.movePointer(0,
                self.app.win.getXSize() // 2,
                self.app.win.getYSize() // 2)
            self._souris_last_x = 0.0
            self._souris_last_y = 0.0

        if any(self.direction.values()):
            yaw_r = math.radians(self.yaw)
            fx, fy = math.sin(yaw_r), math.cos(yaw_r)
            dx_t = dy_t = 0.0
            if self.direction["avant"]:   dx_t += fx;  dy_t += fy
            if self.direction["arriere"]: dx_t -= fx;  dy_t -= fy
            if self.direction["gauche"]:  dx_t -= fy;  dy_t += fx
            if self.direction["droite"]:  dx_t += fy;  dy_t -= fx
            lng = math.sqrt(dx_t**2 + dy_t**2)
            if lng > 0:
                dx_t /= lng; dy_t /= lng
            self.joueur.setX(self.joueur.getX() + dx_t * self.vitesse * dt)
            self.joueur.setY(self.joueur.getY() + dy_t * self.vitesse * dt)
            self.joueur.setH(-math.degrees(math.atan2(dx_t, dy_t)))

        # Gestion intelligente de l'animation pour ne pas couper les actions
        if hasattr(self.joueur, "getCurrentAnim"):
            anim_actuelle = self.joueur.getCurrentAnim()
            # On ne change la boucle de mouvement que si on n'est pas en train de faire une action spéciale
            if anim_actuelle not in ["saut", "poing", "tir"]:
                if any(self.direction.values()):
                    if anim_actuelle != "courir":
                        self.joueur.loop("courir")
                else:
                    if anim_actuelle != "neutre":
                        self.joueur.loop("neutre")
            
        self.cTrav.traverse(self.app.render)
        if self.sol_handler.getNumEntries() > 0:
            self.sol_handler.sortEntries()
            sol_z = self.sol_handler.getEntry(0).getSurfacePoint(self.app.render).z
            self.joueur.setZ(sol_z)

        self._update_camera(dt)
        if len(self.zombies_models) == 0 and self.map_actuelle_idx != 0 and not self.mort:
            self.mort = True
            self._afficher_ecran_victoire()
        self._zombie_sol_counter += 1
        if self._zombie_sol_counter >= 10:
            self._zombie_sol_counter = 0
            self.zombie_cTrav.traverse(self.map_node)
            if self.zombie_sol_handler.getNumEntries() > 0:
                self.zombie_sol_handler.sortEntries()
                sol_z = self.zombie_sol_handler.getEntry(0).getSurfacePoint(self.map_node).z
                for z_id, zombie in self.zombies_models.items():
                    zombie.model.setZ(z_id)
                
        
        ## teleportation niveau 2

        zones = [
                {"pos": (-2.4, 20.4, 0), "rayon": 3.0, "map_idx": 1, "nom": "niveau1"},
                ]
        pos_joueur = self.joueur.getPos()
        for zone in zones:
            dx = pos_joueur.x - zone["pos"][0]
            dy = pos_joueur.y - zone["pos"][1]
            dist = math.sqrt(dx*dx + dy*dy)
            if dist < zone["rayon"]:
                self._afficher_notif(f"Appuyez sur \"Entrer\" pour aller en {zone['nom']}", couleur=HUD_CYAN)
                if self.interaction:
                    self._demander_changement_map(zone["map_idx"])

        return task.cont
    
    def _afficher_ecran_victoire(self):
        self._est_mort = True  # empêche de relancer plusieurs fois
        self.app.taskMgr.remove("mouvement_joueur")
        self._ecran_victoire = DirectFrame(
        frameColor=(0.85, 0.75, 0.55, 0.5),
        frameSize=(-0.7, 0.7, -0.5, 0.5),
        pos=(0, 0, 0),
                    )
        OnscreenText(
        text="NIVEAU TERMINÉ !",
        parent=self._ecran_victoire,
        pos=(0, 0.25),
        scale=0.12,
        fg=(1, 1, 1, 1),
        shadow=(0, 0, 0, 1),
        )
        DirectButton(
        text="Rejouer",
        parent=self._ecran_victoire,
        scale=0.08,
        pos=(0, 0, 0.05),
        frameSize=(-3.2, 3.2, -0.65, 0.90),
        frameColor=(0.55, 0.40, 0.20, 0.95),
        text_fg=(0.15, 0.10, 0.05, 1.0),
        relief=5,
        rolloverSound=None,
        clickSound=None,
        command=self._rejouer,
    )
        DirectButton(
        text="⌂   Retour au Lobby",
        parent=self._ecran_victoire,
        scale=0.08,
        pos=(0, 0, -0.12),
        frameSize=(-3.2, 3.2, -0.65, 0.90),
        frameColor=(0.55, 0.40, 0.20, 0.95),
        text_fg=(0.15, 0.10, 0.05, 1.0),
        relief=5,
        rolloverSound=None,
        clickSound=None,
        command=self._retour_lobby_mort,
    )
        self._liberer_souris()
        self.app.taskMgr.remove("mouvement_joueur")

    def game_over(self):
        self._ecran_mort = DirectFrame(
        frameColor=(0.85, 0.75, 0.55, 0.5),
        frameSize=(-0.7, 0.7, -0.5, 0.5),
        pos=(0, 0, 0),
        )
        OnscreenText(
        text="VOUS ÊTES MORT",
        parent=self._ecran_mort,
        pos=(0, 0.2),
        scale=0.12,
        fg=(1, 1, 1, 1),
        shadow=(0, 0, 0, 1),
        )

        DirectButton(
        text="Rejouer",
        parent=self._ecran_mort,
        scale=0.08,
        pos=(0, 0, 0.08),
        frameSize=(-3.2, 3.2, -0.65, 0.90),
        frameColor=(0.55, 0.40, 0.20, 0.95),
        text_fg=(0.15, 0.10, 0.05, 1.0),
        relief=5,
        rolloverSound=None,
        clickSound=None,
        command=self._rejouer,
        )
        DirectButton(
            text="Retour au Lobby",
            parent=self._ecran_mort,
            scale=0.08,
            pos=(0, 0, -0.12),
            frameSize=(-3.2, 3.2, -0.65, 0.90),
            frameColor=(0.55, 0.40, 0.20, 0.95),
            text_fg=(0.15, 0.10, 0.05, 1.0),
            relief=5,
            rolloverSound=None,
            clickSound=None,
            command=self._retour_lobby_mort,
            )
        self._liberer_souris()
        self.app.taskMgr.remove("mouvement_joueur")
    def _rejouer(self):
        self.sante = 100
        self.hud_vie_barre["frameSize"] = (0, 0.44, 0, 0.048)
        self.hud_vie_texte.setText("PV  100 / 100")
        for zombie in self.zombies:
            zombie.mourir()
        self.zombies.clear()
        self._spawn_vague(nombre=self.niveau*3)
        info= MAPS[self.map_actuelle_idx]
        sx, sy, sz = info["spawn"]
        self.joueur.setPos(sx, sy, sz)
        self._capturer_souris()
        self.app.taskMgr.add(self.mouvement_joueur, "mouvement_joueur")
        self.mort = False
        if hasattr(self,"_ecran_mort"):
            self._ecran_mort.destroy()
        if hasattr(self,"_ecran_victoire"):
            self._ecran_victoire.destroy()
    
    def _retour_lobby_mort(self):
        self.sante = 100
        self.hud_vie_barre["frameSize"] = (0, 0.44, 0, 0.048)
        self.hud_vie_texte.setText("PV  100 / 100")
        self._capturer_souris()
        self.app.taskMgr.add(self.mouvement_joueur, "mouvement_joueur")
        if hasattr(self,"_ecran_mort"):
            self._ecran_mort.destroy()
        if hasattr(self,"_ecran_victoire"):
            self._ecran_victoire.destroy()
        self.mort = False
        self._demander_changement_map(0)
        


    # =========================================================================
    # RÉSEAU
    # =========================================================================

    def update_reseau(self, task):
        if not self._connecte:
            return task.done

        # ── Envoi de la position et de l'animation locale ─────────────────────
        try:
            anim_courante = self.joueur.getCurrentAnim() if hasattr(self.joueur, "getCurrentAnim") else "neutre"
            ma_pos = {
                "x":    round(self.joueur.getX(), 2),
                "y":    round(self.joueur.getY(), 2),
                "z":    round(self.joueur.getZ(), 2),
                "h":    round(self.joueur.getH(), 2),
                "anim": anim_courante,
                "map":  self.map_actuelle_idx,   # ← index de la map courante
            }
            self.client_socket.send((json.dumps(ma_pos) + "\n").encode('utf-8'))
        except (BlockingIOError, OSError):
            pass

        # ── Réception des mises à jour ────────────────────────────────────────
        try:
            readable, _, _ = select.select([self.client_socket], [], [], 0)
            if readable:
                chunk = self.client_socket.recv(4096).decode('utf-8')
                if not chunk:
                    self._on_deconnexion()
                    return task.done
                self._recv_buffer += chunk
                while "\n" in self._recv_buffer:
                    ligne, self._recv_buffer = self._recv_buffer.split("\n", 1)
                    if ligne.strip():
                        self._traiter_donnees(ligne)
        except (BlockingIOError, OSError):
            pass

        return task.again

    def _on_deconnexion(self):
        self._connecte = False
        print("[RESEAU] Déconnecté du serveur.")
        for model in list(self.autres_joueurs_models.items()):
            model.removeNode()
        self.autres_joueurs_models.clear()
        self.autres_joueurs_maps.clear()
        for model in list(self.zombies_models.items()):
            model.removeNode()
        self.zombies_models.clear()
        self.zombies_targets.clear()
        try:
            OnscreenText(
                text="Déconnecté du serveur", pos=(0, 0), scale=0.08,
                fg=(1, 0.2, 0.2, 1), shadow=(0, 0, 0, 0.9),
                align=TextNode.ACenter, parent=self.app.aspect2d,
            )
        except Exception:
            pass

    def _traiter_donnees(self, data_str):
        try:
            tous = json.loads(data_str)
            donnees_joueurs = tous.get("joueurs", {})
            donnees_zombies = tous.get("zombies", {})

            # ── Nettoyer les joueurs déconnectés ──────────────────────────
            ids_recus = {str(k) for k in donnees_joueurs.keys() if str(k) != self.mon_id}
            for j_id in list(self.autres_joueurs_models.keys()):
                if j_id not in ids_recus:
                    self.autres_joueurs_models[j_id].removeNode()
                    del self.autres_joueurs_models[j_id]
                    self.autres_joueurs_maps.pop(j_id, None)
                    print(f"[RESEAU] Joueur {j_id} a quitté la partie.")

            # ── Créer / Mettre à jour les autres joueurs ──────────────────
            for j_id, data in donnees_joueurs.items():
                if str(j_id) == self.mon_id:
                    continue

                map_autre = int(data.get("map", 0))
                meme_map  = (map_autre == self.map_actuelle_idx)

                # Créer le modèle si absent
                if j_id not in self.autres_joueurs_models:
                    chemin = (self.chemin_perso_fallback
                              if self.chemin_perso_fallback
                              else self.chemin_perso)
                    try:
                        model = Actor(chemin)
                        model.loop("neutre")
                    except Exception:
                        model = self.app.loader.loadModel("models/smiley")

                    model.reparentTo(self.app.render)
                    model.setScale(0.5)
                    model.hide()   # masqué par défaut, révélé ci-dessous si même map
                    self.autres_joueurs_models[j_id] = model
                    print(f"[RESEAU] Joueur {j_id} est apparu.")

                if j_id in self.autres_joueurs_models:
                    autre = self.autres_joueurs_models[j_id]
                    self.autres_joueurs_maps[j_id] = map_autre

                    if meme_map:
                        # Même map → afficher et synchroniser
                        autre.show()
                        autre.setPos(data["x"], data["y"], data["z"])
                        autre.setH(data["h"])
                        anim_recue = data.get("anim", "neutre")
                        if hasattr(autre, "getCurrentAnim") and autre.getCurrentAnim() != anim_recue:
                            if anim_recue in ["saut", "poing", "tir"]:
                                autre.play(anim_recue)
                            else:
                                autre.loop(anim_recue)
                    else:
                        # Map différente → masquer sans détruire le modèle
                        autre.hide()
            zombies_recus = set(donnees_zombies.keys())
            
            # Suppression des zombies tués ou disparus du serveur
            for z_id in list(self.zombies_models.keys()):
                if z_id not in zombies_recus:
                    self.zombies_models[z_id].removeNode()
                    del self.zombies_models[z_id]
                    if z_id in self.zombies_targets:
                        del self.zombies_targets[z_id]
                    print(f"[RESEAU] Zombie {z_id} a disparu.")

            # Création ou mise à jour de la cible visuelle
            for z_id, z_data in donnees_zombies.items():
                if z_id not in self.zombies_models:
                    # Tente de charger le modèle de zombie officiel, sinon charge un smiley
                    model, est_fallback = _charger_modele_avec_fallback(
                        self.app.loader, "../zombie1.glb", "models/smiley"
                    )
                    if model:
                        model.reparentTo(self.app.render)
                        # Si c'est le smiley par défaut, on lui applique une couleur verte distinctive
                        if est_fallback:
                            model.setColor(0.2, 0.8, 0.2, 1)
                        model.setPos(z_data["x"], z_data["y"], z_data["z"])
                        model.setH(z_data["h"])
                        self.zombies_models[z_id] = model
                        print(f"[RESEAU] Zombie {z_id} est apparu.")
                
                # Stockage des nouvelles coordonnées pour la tâche d'interpolation (Lerp)
                self.zombies_targets[z_id] = z_data

        except json.JSONDecodeError:
            pass