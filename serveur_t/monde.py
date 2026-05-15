import os
import json
import socket
import select
import math

from panda3d.core import (
    Filename, AmbientLight, DirectionalLight,
    CollisionTraverser, CollisionNode, CollisionHandlerQueue,
    CollisionRay, CollisionSphere, CollisionHandlerPusher,
    BitMask32, TextNode, WindowProperties, Point3, CollisionSegment,
    CardMaker
)
from direct.gui.DirectGui import DirectFrame, OnscreenText
from direct.showbase.ShowBaseGlobal import globalClock
from direct.actor.Actor import Actor
from panda3d.core import BillboardEffect


HUD_VERT  = (0.15, 0.90, 0.25, 1.0)
HUD_JAUNE = (1.00, 0.80, 0.10, 1.0)
HUD_ROUGE = (0.90, 0.10, 0.10, 1.0)
HUD_BLANC = (1.00, 1.00, 1.00, 1.0)
HUD_GRIS  = (0.65, 0.65, 0.65, 1.0)


def _charger_modele_avec_fallback(loader, chemin_principal, fallback="models/smiley"):
    """
    Tente de charger chemin_principal.
    Si le chargement échoue (texture manquante, fichier absent…)
    ou si le modèle est vide, charge le modèle de remplacement.
    Retourne (modele, est_fallback:bool).
    """
    try:
        model = loader.loadModel(chemin_principal)
        if model and not model.isEmpty():
            # Certains formats (ou pilotes) peuvent charger un NodePath vide.
            print(f"[OK] Modele charge : {chemin_principal}")
            return model, False
        print(f"[WARN] Modele vide chargé : {chemin_principal}")
    except Exception as e:
        print(f"[WARN] Impossible de charger {chemin_principal} : {e}")

    print(f"[FALLBACK] Utilisation du modele de remplacement : {fallback}")
    model = loader.loadModel(fallback)
    return model, True


class MondeJeu:
    def __init__(self, app, client_socket, joueur_id):
        self.app                   = app
        self.client_socket         = client_socket
        self.mon_id                = str(joueur_id)
        self.autres_joueurs_models = {}
        self._recv_buffer          = ""
        self._connecte             = True   

        self.sante   = 100
        self.vitesse = 5.0
        self.direction = {"avant": False, "arriere": False,
                          "gauche": False, "droite": False}

        self.yaw   = 0.0
        self.pitch = -10.0
        self.mouse_sensibilite = 40.0
        self._souris_capturee  = False
        self._souris_last_x = 0.0
        self._souris_last_y = 0.0
        self._capturer_souris()
        self.camera_dist = 6.0
        self.camera_dist_cible = 6.0
        self.CAMERA_PIVOT_Z = 1.8
        self.CAMERA_DIST_MIN = 2.0
        self.CAMERA_DIST_MAX = 10.0
        self.camera_pos_lissee = None
        self.zombies = []
        self.zombies_pv = {}
        # ── Chemins ───────────────────────────────────────────────────────────
        dossier_actuel = os.path.dirname(os.path.abspath(__file__))
        dossier_parent = os.path.dirname(dossier_actuel)

        chemin_carte      = Filename.fromOsSpecific(
            os.path.join(dossier_parent, "niveau.glb"))
        self.chemin_perso = Filename.fromOsSpecific(
            os.path.join(dossier_parent, "animations.glb"))
        self.chemin_zombie= Filename.fromOsSpecific(
            os.path.join(dossier_parent, "zombie2.glb"))

        # ── Map ───────────────────────────────────────────────────────────────
        self.map, map_fallback = _charger_modele_avec_fallback(
            self.app.loader, chemin_carte, "models/environment"
        )
        self.map.reparentTo(self.app.render)
        self.map.setPos(0, 0, 0)
        self.map.setCollideMask(BitMask32.bit(1))
        if map_fallback:
            self.map.setScale(2)
            print("[INFO] Map de remplacement chargee (environment).")

        # ── Joueur ────────────────────────────────────────────────────────────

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
        self.joueur.setPos(-13.17, -16.07, 10.0)
    
        self.joueur.setScale(0.5)
        self.joueur.setCollideMask(BitMask32.bit(2))

        if not perso_fallback:
            self.joueur.loop("neutre")

        # self.joueur, perso_fallback = _charger_modele_avec_fallback(
        #     self.app.loader, self.chemin_perso, "models/smiley"
        # )
        # self.joueur.reparentTo(self.app.render)
        # self.joueur.setPos(-13.17, -16.07,10.0 )
        # self.joueur.setScale(0.5)
        # self.joueur.setCollideMask(BitMask32.bit(2))
        # if perso_fallback:
        #     self.chemin_perso_fallback = "models/smiley"
        #     print("[INFO] Personnage de remplacement (smiley). Ajoutez texture-b.png dans /Textures/")
        # else:
        #     self.chemin_perso_fallback = None

        # ── Collisions ────────────────────────────────────────────────────────
        self._init_collisions()

        # ── Caméra TPS ────────────────────────────────────────────────────────
        self.app.camera.reparentTo(self.app.render)
        self._update_camera()
        z= self._spwawner_zombie(-13.17,-16.07, 12.0)
        
        self.zombies.append(z)
        self.zombies_pv[id(z)] = 100  # PV initiaux pour chaque zombie

        # ── Lumières ──────────────────────────────────────────────────────────
        alight = AmbientLight("ambiant")
        alight.setColor((0.55, 0.55, 0.55, 1))
        self.app.render.setLight(self.app.render.attachNewNode(alight))

        dlight = DirectionalLight("directionnel")
        dlight.setColor((0.90, 0.85, 0.75, 1))
        dlnp = self.app.render.attachNewNode(dlight)
        dlnp.setHpr(45, -55, 0)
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

        # ── Tasks ─────────────────────────────────────────────────────────────
        self.app.taskMgr.add(self.mouvement_joueur, "mouvement_joueur")
        self.app.taskMgr.add(self.update_reseau,    "update_reseau")
        self.app.taskMgr.add(self._update_hud_task, "update_hud")

        print(f"[JEU] Joueur #{self.mon_id} prêt  |  ZQSD = déplacer  |  Échap = libérer souris")

     # =========================================================================
    # ANIMATIONS
    # =========================================================================

    def _anim_saut(self):
        self.joueur.play("saut")

    def _anim_poing(self):
        self.joueur.play("poing")
    
    def _anim_tir(self):
        self.joueur.play("tir")
    
    def _spwawner_zombie(self, x, y, z):
        print(f"[DEBUG] Chargement zombie : {self.chemin_zombie}")
        zombie = Actor(self.chemin_zombie)
        print(f"[DEBUG] Zombie chargé, isEmpty: {zombie.isEmpty()}")
        zombie.reparentTo(self.app.render)
        zombie.setPos(x, y, z)
        zombie.setScale(2.0)
        try:
            zombie.loop("neutre")
        except:
            pass
        
        cm= CardMaker("barre")
        cm.setFrame(-1, 1, -0.1, 0.1)
        barre_fond = zombie.attachNewNode(cm.generate())
        barre_fond.setPos(0, 0, 3.5)
        barre_fond.setColor(0.2, 0.2, 0.2, 1)
        barre_fond.setBillboardAxis()

        cm.setFrame(-1, 1, -0.08, 0.08)
        barre_vie = zombie.attachNewNode(cm.generate())
        barre_vie.setPos(0, 0, 3.5)
        barre_vie.setColor(0.15, 0.90, 0.25, 1)
        barre_vie.setBillboardAxis()

        zombie.setPythonTag("barre_vie", barre_vie)
        return zombie
    
    def _attaquer(self):
        self.joueur.play("poing")
        pj = self.joueur.getPos()
        for zombie in list(self.zombies):
            dist=(zombie.getPos() - pj).length()
            if dist <2.0:
                self.zombies_pv[id(zombie)] -= 25
                print(f"[COMBAT] Zombie touché ! PV : {self.zombies_pv[id(zombie)]}")
                ratio = self.zombies_pv[id(zombie)] / 100.0
                barre = zombie.getPythonTag("barre_vie")
                if barre:
                    barre.setScale(ratio * 0.5, 1.0, 0.12)
                if ratio > 0.5:
                    barre.setColor(0.15, 0.90, 0.25, 1)  # vert
                elif ratio > 0.25:
                    barre.setColor(1.0, 0.80, 0.10, 1)   # jaune
                else:
                    barre.setColor(0.90, 0.10, 0.10, 1)
                if self.zombies_pv[id(zombie)] <= 0:
                    print(f"[COMBAT] Zombie éliminé !")
                    zombie.removeNode()
                    self.zombies.remove(zombie)
                    del self.zombies_pv[id(zombie)]

    # =========================================================================
    # SOURIS
    # =========================================================================

    def _capturer_souris(self):
        props = WindowProperties()
        props.setCursorHidden(True)
        props.setMouseMode(WindowProperties.M_relative)
        self.app.win.requestProperties(props)
        self._souris_capturee = True

        self.app.accept("mouse3",    self._anim_tir)
        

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
    # CAMÉRA
    # =========================================================================

    def _update_camera(self, dt=0):
        dist    = 8.0
        yaw_r   = math.radians(self.yaw)
        pitch_r = math.radians(self.pitch)
        dx = -dist * math.sin(yaw_r) * math.cos(pitch_r)
        dy = -dist * math.cos(yaw_r) * math.cos(pitch_r)
        dz =  dist * math.sin(pitch_r) + 1.8
        pj = self.joueur.getPos()

        # Point de visée : légèrement au-dessus du centre du joueur
        pivot = Point3(pj.x, pj.y, pj.z + self.CAMERA_PIVOT_Z)

        # ── 2. Calcul de la position idéale (sphère TPS) ─────────────────────
        ox = -dist * math.sin(yaw_r) * math.cos(pitch_r)
        oy = -dist * math.cos(yaw_r) * math.cos(pitch_r)
        oz =  dist * math.sin(pitch_r) + self.CAMERA_PIVOT_Z
        cam_ideale = Point3(pj.x + ox, pj.y + oy, pj.z + oz)

        # ── 3. Collision caméra : réduction si mur entre joueur et caméra ─────
        # Ignorée si dt==0 (appel depuis __init__, scène pas encore prête)
        ##dist_safe = self._test_collision_camera(pivot, cam_ideale) if dt > 0 else dist
        ##if dist_safe < dist:
        #    ratio = dist_safe / max(dist, 0.001)
         #   cam_ideale = Point3(
          #      pj.x + ox * ratio,
           #     pj.y + oy * ratio,
            #    pj.z + oz * ratio,
            #)
        dist_safe=dist    
        # ── 4. Lissage de la position (évite les saccades) ───────────────────
        if self.camera_pos_lissee is None:
            # Initialisation au premier appel
            self.camera_pos_lissee = [cam_ideale.x, cam_ideale.y, cam_ideale.z]
        else:
            fac = min(1.0, dt * 15.0)   # vitesse de rattrapage
            self.camera_pos_lissee[0] += (cam_ideale.x - self.camera_pos_lissee[0]) * fac
            self.camera_pos_lissee[1] += (cam_ideale.y - self.camera_pos_lissee[1]) * fac
            self.camera_pos_lissee[2] += (cam_ideale.z - self.camera_pos_lissee[2]) * fac

        # ── 5. Appliquer la position et orienter vers le pivot ────────────────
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

        self.hud_aide = OnscreenText(
            text="ZQSD : déplacer   |   Souris : orienter   |   Échap : libérer curseur",
            pos=(-1.68, 0.91), scale=0.036,
            fg=(1,1,1,0.80), shadow=(0,0,0,0.6),
            align=TextNode.ALeft, parent=a2d)
        self.app.taskMgr.doMethodLater(
            5.0, lambda t: (self.hud_aide.hide(), t.done)[1], "cacher_aide")

        self.hud_notif = OnscreenText(
            text=f"Connecté en tant que Joueur #{self.mon_id}",
            pos=(0, 0.65), scale=0.055,
            fg=HUD_VERT, shadow=(0,0,0,0.9),
            align=TextNode.ACenter, parent=a2d)
        self.app.taskMgr.doMethodLater(
            4.0, lambda t: (self.hud_notif.hide(), t.done)[1], "cacher_notif")

        # Avertissement assets manquants 
        warnings = []
        if perso_fallback:
            warnings.append("character-b.glb : texture-b.png manquante dans /Textures/")
        if map_fallback:
            warnings.append("lobby_jeu.glb introuvable - map de remplacement utilisée")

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
        total = 1 + len(self.autres_joueurs_models)
        self.hud_joueurs.setText(f"Joueurs en ligne : {total}")
        return task.cont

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
            self.yaw   -= dx * self.mouse_sensibilite
            self.pitch  = max(-55.0, min(15.0,
                          self.pitch + dy * self.mouse_sensibilite))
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

        if any(self.direction.values()):
            if self.joueur.getCurrentAnim() != "zombie_walk-a":
                self.joueur.loop("zombie_walk-a")
        else:
            if self.joueur.getCurrentAnim() != "neutre":
                self.joueur.loop("neutre")

            
        self.cTrav.traverse(self.app.render)
        if self.sol_handler.getNumEntries() > 0:
            self.sol_handler.sortEntries()
            sol_z = self.sol_handler.getEntry(0).getSurfacePoint(
                self.app.render).z
            self.joueur.setZ(sol_z)

        self._update_camera(dt)
        return task.cont

    # =========================================================================
    # RÉSEAU
    # =========================================================================

    def update_reseau(self, task):
        if not self._connecte:
            return task.done

        # ── Envoi de la position locale ───────────────────────────────────────
        try:
            ma_pos = {
                "x": round(self.joueur.getX(), 2),
                "y": round(self.joueur.getY(), 2),
                "z": round(self.joueur.getZ(), 2),
                "h": round(self.joueur.getH(), 2),
            }
            self.client_socket.send((json.dumps(ma_pos) + "\n").encode('utf-8'))
        except (BlockingIOError, OSError):
            pass

        # ── Réception des mises à jour (broadcast du serveur) ─────────────────
        try:
            readable, _, _ = select.select([self.client_socket], [], [], 0)
            if readable:
                chunk = self.client_socket.recv(4096).decode('utf-8')
                if not chunk:
                    # Le serveur a coupé la connexion
                    self._on_deconnexion()
                    return task.done
                self._recv_buffer += chunk
                while "\n" in self._recv_buffer:
                    ligne, self._recv_buffer = self._recv_buffer.split("\n", 1)
                    if ligne.strip():
                        self._traiter_donnees(ligne)
        except (BlockingIOError, OSError):
            pass

        return task.cont

    def _on_deconnexion(self):
        """Appelé quand le serveur ferme la connexion."""
        self._connecte = False
        print("[RESEAU] Déconnecté du serveur.")
        # Supprimer tous les modèles des autres joueurs
        for j_id, model in list(self.autres_joueurs_models.items()):
            model.removeNode()
        self.autres_joueurs_models.clear()
        # Afficher un message HUD
        try:
            OnscreenText(
                text="Déconnecté du serveur",
                pos=(0, 0),
                scale=0.08,
                fg=(1, 0.2, 0.2, 1),
                shadow=(0, 0, 0, 0.9),
                align=TextNode.ACenter,
                parent=self.app.aspect2d,
            )
        except Exception:
            pass

    def _traiter_donnees(self, data_str):
        try:
            tous = json.loads(data_str)

            # Supprimer les modèles des joueurs qui ont quitté 
            ids_recus = {str(k) for k in tous.keys() if str(k) != self.mon_id}
            for j_id in list(self.autres_joueurs_models.keys()):
                if j_id not in ids_recus:
                    self.autres_joueurs_models[j_id].removeNode()
                    del self.autres_joueurs_models[j_id]
                    print(f"[RESEAU] Joueur {j_id} a quitté la partie.")

            # Ajouter / mettre à jour les autres joueurs 
            for j_id, pos in tous.items():
                if str(j_id) == self.mon_id:
                    continue
                if j_id not in self.autres_joueurs_models:
                    chemin = (self.chemin_perso_fallback
                              if self.chemin_perso_fallback
                              else self.chemin_perso)
                    model = self.app.loader.loadModel(chemin)
                    if model:
                        model.reparentTo(self.app.render)
                        self.autres_joueurs_models[j_id] = model
                        print(f"[RESEAU] Joueur {j_id} est apparu.")
                if j_id in self.autres_joueurs_models:
                    self.autres_joueurs_models[j_id].setPos(
                        pos["x"], pos["y"], pos["z"])
                    self.autres_joueurs_models[j_id].setH(pos["h"])

        except json.JSONDecodeError:
            pass