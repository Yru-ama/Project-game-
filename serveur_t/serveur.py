import socket
import threading
import json

HOST         = '127.0.0.1'
PORT         = 5555
MAX_JOUEURS  = 4

joueurs      = {}   # { id: {"x","y","z","h"} }
connections  = {}   # { id: conn }
lock         = threading.Lock()


# ─────────────────────────────────────────────────────────────────────────────
# Diffuse le snapshot à TOUS les clients connectés
# ─────────────────────────────────────────────────────────────────────────────
def broadcast(snapshot):
    data = (json.dumps(snapshot) + "\n").encode('utf-8')
    for cid, conn in list(connections.items()):
        try:
            conn.sendall(data)
        except OSError:
            pass   # gerer_client


# ─────────────────────────────────────────────────────────────────────────────
# Thread par joueur
# ─────────────────────────────────────────────────────────────────────────────
def gerer_client(conn, addr, joueur_id):
    print(f"[+] Joueur {joueur_id} connecté depuis {addr}")

    with lock:
        joueurs[joueur_id]     = {"x": 0.0, "y": 0.0, "z": 0.0, "h": 0.0}
        connections[joueur_id] = conn

    # Envoyer l'ID au client (terminer par \n pour éviter toute ambiguïté)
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

                    # Diffuser à tous les joueurs
                        broadcast(snapshot)

                except json.JSONDecodeError:
                    pass   # message corrompu → on l'ignore

    except (ConnectionResetError, BrokenPipeError, OSError):
        pass
    finally:
        print(f"[-] Joueur {joueur_id} déconnecté.")
        with lock:
            joueurs.pop(joueur_id, None)
            connections.pop(joueur_id, None)
            snapshot = dict(joueurs)

        # Pour fair disparaitre le joueur chez les autres
        broadcast(snapshot)
        conn.close()



def demarrer_serveur():
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind((HOST, PORT))
    serveur.listen()
    print(f"[SERVEUR] En écoute sur {HOST}:{PORT} — {MAX_JOUEURS} joueurs max")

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