import socket
import threading
import json
import math
import random
import time

HOST              = '0.0.0.0'
PORT              = 5555
DISCOVERY_PORT    = 5556
MAX_JOUEURS       = 4
VITESSE_ZOMBIE    = 2.0

joueurs      = {}
connections  = {}
lock         = threading.Lock()

zombies         = {}   # {int zombie_id: {"x": float, "y": float, "pv": int}}
zombie_lock     = threading.Lock()
zombie_compteur = 0


def _dist2(ax, ay, bx, by):
    return math.sqrt((ax - bx) ** 2 + (ay - by) ** 2)


def spawner_vague(nombre=3, rayon=20):
    global zombie_compteur
    with zombie_lock:
        for _ in range(nombre):
            zombie_compteur += 1
            zombies[zombie_compteur] = {
                "x": random.uniform(-rayon, rayon),
                "y": random.uniform(-rayon, rayon),
                "pv": 100,
            }
    print(f"[JEU] Vague : {nombre} zombies spawned (total : {len(zombies)})")


# ─────────────────────────────────────────────────────────────────────────────
# Thread de découverte UDP
# ─────────────────────────────────────────────────────────────────────────────
def thread_discovery():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', DISCOVERY_PORT))
    print(f"[DISCOVERY] En écoute UDP sur le port {DISCOVERY_PORT}")

    while True:
        try:
            data, addr = sock.recvfrom(1024)
            if data.strip() == b"Z-VILLAGE-DISCOVER":
                reponse = json.dumps({
                    "host": socket.gethostbyname(socket.gethostname()),
                    "port": PORT,
                    "joueurs": len(joueurs),
                    "max": MAX_JOUEURS,
                }).encode('utf-8')
                sock.sendto(reponse, addr)
                print(f"[DISCOVERY] Répondu à {addr[0]}")
        except Exception as e:
            print(f"[DISCOVERY] Erreur : {e}")


# ─────────────────────────────────────────────────────────────────────────────
# Broadcast — inclut désormais l'état des zombies
# ─────────────────────────────────────────────────────────────────────────────
def broadcast(snapshot):
    with zombie_lock:
        z_snap = {
            k: {"x": round(v["x"], 2), "y": round(v["y"], 2), "pv": v["pv"]}
            for k, v in zombies.items()
        }
    paquet = {"joueurs": snapshot, "zombies": z_snap}
    data = (json.dumps(paquet) + "\n").encode('utf-8')
    for cid, conn in list(connections.items()):
        try:
            conn.sendall(data)
        except OSError:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# Thread jeu — déplace les zombies vers le joueur le plus proche
# ─────────────────────────────────────────────────────────────────────────────
def boucle_jeu():
    derniere = time.time()
    while True:
        time.sleep(0.1)
        maintenant = time.time()
        dt = maintenant - derniere
        derniere = maintenant

        with lock:
            joueurs_snap = {k: dict(v) for k, v in joueurs.items()}

        joueurs_combat = {k: v for k, v in joueurs_snap.items()
                          if v.get("map", 0) != 0}
        if not joueurs_combat:
            continue

        with zombie_lock:
            for z in zombies.values():
                nearest = min(
                    joueurs_combat.values(),
                    key=lambda p: (p["x"] - z["x"]) ** 2 + (p["y"] - z["y"]) ** 2,
                )
                dx = nearest["x"] - z["x"]
                dy = nearest["y"] - z["y"]
                dist = _dist2(z["x"], z["y"], nearest["x"], nearest["y"])
                if dist > 1.0:
                    z["x"] += (dx / dist) * VITESSE_ZOMBIE * dt
                    z["y"] += (dy / dist) * VITESSE_ZOMBIE * dt

        with lock:
            snap = dict(joueurs)
        broadcast(snap)


# ─────────────────────────────────────────────────────────────────────────────
# Thread par joueur
# ─────────────────────────────────────────────────────────────────────────────
def gerer_client(conn, addr, joueur_id):
    print(f"[+] Joueur {joueur_id} connecté depuis {addr}")

    with lock:
        joueurs[joueur_id]     = {"x": 0.0, "y": 0.0, "z": 0.0, "h": 0.0, "anim": "neutre", "map": 0}
        connections[joueur_id] = conn

    try:
        conn.sendall((str(joueur_id) + "\n").encode('utf-8'))
    except OSError as e:
        print(f"[!] Impossible d'envoyer l'ID à {joueur_id} : {e}")
        with lock:
            joueurs.pop(joueur_id, None)
            connections.pop(joueur_id, None)
        conn.close()
        return

    buffer = ""
    try:
        while True:
            data = conn.recv(4096).decode('utf-8')
            if not data:
                break
            buffer += data
            while "\n" in buffer:
                ligne, buffer = buffer.split("\n", 1)
                ligne = ligne.strip()
                if not ligne:
                    continue
                try:
                    msg = json.loads(ligne)
                    msg_type = msg.get("type")

                    if msg_type == "attaque_zombie":
                        # Un joueur a frappé un zombie
                        zombie_id = int(msg["zombie_id"])
                        with zombie_lock:
                            if zombie_id in zombies:
                                zombies[zombie_id]["pv"] -= 25
                                if zombies[zombie_id]["pv"] <= 0:
                                    del zombies[zombie_id]
                                    print(f"[JEU] Zombie {zombie_id} éliminé par joueur {joueur_id}")
                        with lock:
                            snap = dict(joueurs)
                        broadcast(snap)

                    elif msg_type == "rejouer":
                        # Nouvelle vague seulement si aucun zombie n'existe
                        with zombie_lock:
                            nb_zombies = len(zombies)
                        if nb_zombies == 0:
                            spawner_vague(nombre=3)
                            with lock:
                                snap = dict(joueurs)
                            broadcast(snap)

                    else:
                        # Mise à jour de position normale
                        with lock:
                            ancien_map = joueurs.get(joueur_id, {}).get("map", 0)
                            nouveau_map = msg.get("map", 0)
                            joueurs[joueur_id] = msg
                            snapshot = dict(joueurs)

                        # Spawn des zombies à l'entrée d'une map de combat
                        if ancien_map == 0 and nouveau_map != 0:
                            with zombie_lock:
                                besoin_spawn = not zombies
                            if besoin_spawn:
                                nb_zombies = 3 + (nouveau_map - 1) * 2
                                spawner_vague(nombre=nb_zombies)

                        # Nettoyage si tous les joueurs sont sur le Lobby
                        tous_sur_lobby = all(v.get("map", 0) == 0
                                             for v in snapshot.values())
                        if tous_sur_lobby:
                            with zombie_lock:
                                if zombies:
                                    zombies.clear()
                                    print("[JEU] Tous sur Lobby — zombies supprimés")

                        broadcast(snapshot)

                except json.JSONDecodeError:
                    pass
    except (ConnectionResetError, BrokenPipeError, OSError):
        pass
    finally:
        print(f"[-] Joueur {joueur_id} déconnecté.")
        with lock:
            joueurs.pop(joueur_id, None)
            connections.pop(joueur_id, None)
            snapshot = dict(joueurs)
        broadcast(snapshot)
        conn.close()


def demarrer_serveur():
    t_disc = threading.Thread(target=thread_discovery, daemon=True)
    t_disc.start()

    t_jeu = threading.Thread(target=boucle_jeu, daemon=True)
    t_jeu.start()

    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind((HOST, PORT))
    serveur.listen()

    try:
        ip_locale = socket.gethostbyname(socket.gethostname())
    except Exception:
        ip_locale = "inconnue"

    print(f"[SERVEUR] En écoute sur toutes les interfaces — port {PORT}")
    print(f"[SERVEUR] IP locale : {ip_locale}:{PORT}")
    print(f"[SERVEUR] Découverte automatique active sur UDP:{DISCOVERY_PORT}")
    print(f"[SERVEUR] Capacité : {MAX_JOUEURS} joueurs max")

    compteur_id = 1
    while True:
        conn, addr = serveur.accept()

        with lock:
            nb_joueurs = len(joueurs)

        if nb_joueurs >= MAX_JOUEURS:
            print(f"[SERVEUR] Refus de {addr} : serveur plein ({MAX_JOUEURS}/{MAX_JOUEURS})")
            try:
                conn.sendall(b"FULL\n")
            except OSError:
                pass
            conn.close()
            continue

        t = threading.Thread(
            target=gerer_client,
            args=(conn, addr, compteur_id),
            daemon=True,
        )
        t.start()
        compteur_id += 1


if __name__ == "__main__":
    demarrer_serveur()
