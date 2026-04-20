import socket
import threading
import json

HOST              = '0.0.0.0'
PORT              = 5555
DISCOVERY_PORT    = 5556   # Port UDP utilisé pour la découverte automatique
MAX_JOUEURS       = 4

joueurs      = {}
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
# Thread par joueur
# ─────────────────────────────────────────────────────────────────────────────
def gerer_client(conn, addr, joueur_id):
    print(f"[+] Joueur {joueur_id} connecté depuis {addr}")

    with lock:
        joueurs[joueur_id]     = {"x": 0.0, "y": 0.0, "z": 0.0, "h": 0.0, "anim": "neutre"}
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
                    position = json.loads(ligne)
                    with lock:
                        joueurs[joueur_id] = position
                        snapshot = dict(joueurs)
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
    # Lancer le thread de découverte UDP en arrière-plan
    t_disc = threading.Thread(target=thread_discovery, daemon=True)
    t_disc.start()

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