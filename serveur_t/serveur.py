import socket
import threading
import json
import time
import math

HOST              = '0.0.0.0'
PORT              = 5555
DISCOVERY_PORT    = 5556   # Port UDP utilisé pour la découverte automatique
MAX_JOUEURS       = 4

joueurs      = {}
zombies = {}
connections  = {}
lock         = threading.Lock()


# ─────────────────────────────────────────────────────────────────────────────
# Thread de découverte UDP
# Le serveur répond à tout broadcast "Z-VILLAGE-DISCOVER" avec son IP et port.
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
# Diffuse le snapshot à TOUS les clients connectés
# ─────────────────────────────────────────────────────────────────────────────
def broadcast(snapshot):
    data = (json.dumps(snapshot) + "\n").encode('utf-8')
    for cid, conn in list(connections.items()):
        try:
            conn.sendall(data)
        except OSError:
            pass

# ─────────────────────────────────────────────────────────────────────────────
# Tickrate Zombie
# ─────────────────────────────────────────────────────────────────────────────
def thread_tickrate():
    tick_rate = 15
    interval = 1.0 / tick_rate
    print(f"[SERVEUR] Boucle logique démarrée à {tick_rate} Hz")
    
    # Génération initiale de 10 zombies 
    with lock:
        for i in range(1, 11):
            zombies[f"zombie_{i}"] = {
                "x": float(i * 4 - 20),
                "y": float(i * 3 - 15),
                "z": 0.0,
                "h": 0.0,
                "pv": 100
            }

    while True:
        start_time = time.time()
        
        with lock:
            # L'IA ne tourne que si au moins un joueur est connecté
            if joueurs:
                for zid, zpos in zombies.items():
                    # 1. Trouver le joueur le plus proche
                    cible_id = None
                    dist_min = float('inf')
                    for jid, jpos in joueurs.items():
                        d = math.sqrt((jpos["x"] - zpos["x"])**2 + (jpos["y"] - zpos["y"])**2)
                        if d < dist_min:
                            dist_min = d
                            cible_id = jid
                    
                    # 2. Se déplacer vers la cible
                    if cible_id is not None:
                        jpos = joueurs[cible_id]
                        dx = jpos["x"] - zpos["x"]
                        dy = jpos["y"] - zpos["y"]
                        distance = math.sqrt(dx**2 + dy**2)
                        
                        if distance > 1.2:  # S'arrêter juste avant d'entrer en collision géométrique interne
                            vitesse = 3.5  # Vitesse de course des zombies
                            zpos["x"] += (dx / distance) * vitesse * interval
                            zpos["y"] += (dy / distance) * vitesse * interval
                            
                            # Calcul de l'orientation (Heading) alignée avec Panda3D
                            angle = -math.degrees(math.atan2(dx, dy))
                            zpos["h"] = round(angle, 2)
                            
                            zpos["x"] = round(zpos["x"], 2)
                            zpos["y"] = round(zpos["y"], 2)
            
            # 3. Préparation et envoi du paquet combiné (Snapshot)
            snapshot = {
                "joueurs": dict(joueurs),
                "zombies": dict(zombies)
            }
            broadcast(snapshot)
            
        elapsed = time.time() - start_time
        time.sleep(max(0.001, interval - elapsed))


# ─────────────────────────────────────────────────────────────────────────────
# Thread par joueur
# ─────────────────────────────────────────────────────────────────────────────
def gerer_client(conn, addr, joueur_id):
    print(f"[+] Joueur {joueur_id} connecté depuis {addr}")

    with lock:
        joueurs[joueur_id]     = {"x": 0.0, "y": 0.0, "z": 0.0, "h": 0.0}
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
            
            besoin_broadcast = False
            
            while "\n" in buffer:
                ligne, buffer = buffer.split("\n", 1)
                ligne = ligne.strip()
                if not ligne:
                    continue
                try:
                    position = json.loads(ligne)
                    with lock:
                        joueurs[joueur_id] = position
                    besoin_broadcast = True
                except json.JSONDecodeError:
                    pass
            
            # --- LA CORRECTION EST LÀ : EN DEHORS DE LA BOUCLE ---
            if besoin_broadcast:
                with lock:
                    snapshot = dict(joueurs)
                broadcast(snapshot)
                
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
    # Lancer le thread de découverte UDP en arrière-plan
    t_disc = threading.Thread(target=thread_discovery, daemon=True)
    t_disc.start()
    t_tick = threading.Thread(target=thread_tickrate, daemon=True)
    t_tick.start()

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