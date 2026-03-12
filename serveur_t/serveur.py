"""import socket
import threading
import json

HOST = '127.0.0.1' # Adresse locale
PORT = 5555

joueurs = {} # Dictionnaire pour stocker les positions des joueurs

def gerer_client(conn, addr, joueur_id):
    print(f"Nouveau joueur connecté : {joueur_id} ({addr})")
    
    # Position de départ par défaut
    joueurs[joueur_id] = {"x": 0, "y": 0, "z": 0, "h": 0}
    
    # Envoi de l'ID au joueur
    conn.send(str(joueur_id).encode('utf-8'))
    
    while True:
        try:
            # Recevoir les données du joueur (sa position)
            data = conn.recv(1024).decode('utf-8')
            if not data:
                break
            
            # Mettre à jour la position
            position = json.loads(data)
            joueurs[joueur_id] = position
            
            # Renvoyer la position de TOUS les joueurs
            conn.send(json.dumps(joueurs).encode('utf-8'))
            
        except:
            break

    print(f"Joueur déconnecté : {joueur_id}")
    del joueurs[joueur_id]
    conn.close()

def demarrer_serveur():
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.bind((HOST, PORT))
    serveur.listen()
    print(f"Serveur démarré sur {HOST}:{PORT}. En attente de joueurs...")
    
    compteur_id = 1
    while True:
        conn, addr = serveur.accept()
        thread = threading.Thread(target=gerer_client, args=(conn, addr, compteur_id))
        thread.start()
        compteur_id += 1

if __name__ == "__main__":
    demarrer_serveur()"""

import socket
import threading
import json

HOST = '127.0.0.1'
PORT = 5555

joueurs      = {}   # { id: {"x","y","z","h"} }
joueurs_lock = threading.Lock()


def gerer_client(conn, addr, joueur_id):
    print(f"[+] Joueur {joueur_id} connecté depuis {addr}")

    with joueurs_lock:
        joueurs[joueur_id] = {"x": 0.0, "y": 0.0, "z": 0.0, "h": 0.0}

    # Envoyer l'ID au client
    conn.send(str(joueur_id).encode('utf-8'))

    buffer = ""
    try:
        while True:
            data = conn.recv(1024).decode('utf-8')
            if not data:
                break

            buffer += data
            # Traiter chaque message terminé par \n
            while "\n" in buffer:
                ligne, buffer = buffer.split("\n", 1)
                ligne = ligne.strip()
                if not ligne:
                    continue
                try:
                    position = json.loads(ligne)
                    with joueurs_lock:
                        joueurs[joueur_id] = position
                        snapshot = dict(joueurs)   # copie pour éviter le deadlock

                    # Renvoyer la position de TOUS les joueurs
                    conn.send((json.dumps(snapshot) + "\n").encode('utf-8'))
                except json.JSONDecodeError:
                    pass

    except (ConnectionResetError, BrokenPipeError, OSError):
        pass
    finally:
        print(f"[-] Joueur {joueur_id} déconnecté.")
        with joueurs_lock:
            joueurs.pop(joueur_id, None)
        conn.close()


def demarrer_serveur():
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind((HOST, PORT))
    serveur.listen()
    print(f"[SERVEUR] En écoute sur {HOST}:{PORT} — En attente de joueurs...")

    compteur_id = 1
    while True:
        conn, addr = serveur.accept()
        t = threading.Thread(
            target=gerer_client,
            args=(conn, addr, compteur_id),
            daemon=True,
        )
        t.start()
        compteur_id += 1


if __name__ == "__main__":
    demarrer_serveur()