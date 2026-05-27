# Z-Village — Manuel d'installation et d'utilisation

> Jeu de survie zombie multijoueur en vue troisième personne  
> Moteur : Panda3D · Réseau local (LAN) · Jusqu'à 4 joueurs · Windows 10 / 11

---

## PARTIE 1 — MANUEL D'INSTALLATION

---

### 1. Prérequis système

| Élément | Minimum requis |
|---|---|
| Système d'exploitation | Windows 10 64 bits ou Windows 11 |
| Processeur | Intel Core i3 / AMD Ryzen 3 (2 GHz+) |
| Mémoire RAM | 4 Go |
| Carte graphique | Compatible OpenGL 2.0 |
| Espace disque | 300 Mo libres |
| Réseau | Wi-Fi ou Ethernet (réseau local partagé) |
| Droits | Administrateur requis pour l'installation |

Aucune installation de Python ou de Panda3D n'est nécessaire : tous les composants sont inclus dans l'installateur.

---

### 2. Procédure d'installation

#### Étape 1 — Lancer l'installateur

Double-cliquez sur le fichier **`ZVillage_Setup.exe`**.

> Si Windows affiche un avertissement SmartScreen («Application inconnue»), cliquez sur **Informations complémentaires»** puis **«Exécuter quand même»**.

#### Étape 2 — Contrôle de compte utilisateur

Cliquez sur **Oui** lorsque Windows demande l'autorisation administrateur.

#### Étape 3 — Écran de bienvenue

L'assistant d'installation s'ouvre. Cliquez sur **Suivant**.

#### Étape 4 — Choix du dossier d'installation

Le chemin par défaut est :

```
C:\Program Files\ZVillage\
```

Vous pouvez le modifier en cliquant sur **Parcourir**. Cliquez sur **Suivant** pour confirmer.

#### Étape 5 — Sélection des composants

| Composant | Description | Recommandé |
|---|---|---|
| Fichiers du jeu (client) | Nécessaire pour jouer | Toujours |
| Serveur de jeu | Nécessaire pour héberger une partie | Oui si hôte |
| Raccourci Bureau | Crée une icône sur le Bureau | Oui |
| Raccourci Menu Démarrer | Ajoute une entrée dans le Menu Démarrer | Oui |

Cliquez sur **Suivant**.

#### Étape 6 — Lancement de l'installation

Cliquez sur **Installer**. La barre de progression suit la copie des fichiers.

#### Étape 7 — Fin de l'installation

Une fois terminé, cochez **«Lancer Z-Village»** si vous souhaitez démarrer le jeu immédiatement, puis cliquez sur **Terminer**.

---

### 3. Configuration du pare-feu (machine hôte uniquement)

Le serveur de jeu utilise les ports suivants :

| Port | Protocole | Usage |
|---|---|---|
| 5555 | TCP | Communication de jeu (positions, zombies, chat) |
| 5556 | UDP | Découverte automatique du serveur sur le réseau local |

**Pour ouvrir les ports automatiquement :**

1. Ouvrez le dossier d'installation (`C:\Program Files\ZVillage\`).
2. Faites un clic droit sur **`Ouvrir_port_5555.bat`**.
3. Choisissez **«&nbsp;Exécuter en tant qu'administrateur&nbsp;»**.
4. La console s'ouvre et se ferme automatiquement.

> Ce script utilise `netsh advfirewall` — aucun logiciel tiers n'est requis.

---

### 4. Mise à jour du jeu

Pour mettre à jour Z-Village, relancez simplement le nouvel installateur **`ZVillage_Setup.exe`**. L'assistant détecte l'installation existante et remplace automatiquement les fichiers modifiés. Vos paramètres ne sont pas effacés.

---

### 5. Désinstallation

**Via le Panneau de configuration :**

1. Ouvrez **Paramètres Windows → Applications**.
2. Recherchez **Z-Village** dans la liste.
3. Cliquez sur **Désinstaller**.
4. Suivez l'assistant de désinstallation.

**Via le Menu Démarrer :**

Ouvrez **Menu Démarrer → Z-Village → Désinstaller Z-Village**.

> La désinstallation supprime tous les fichiers installés. Les journaux créés dans `%APPDATA%\MonJeu\` (ex. `output.log`) ne sont pas supprimés.

---

## PARTIE 2 — MANUEL D'UTILISATION

---

### 6. Lancer le jeu

#### Joueur simple (client)

Double-cliquez sur **`Z-Village`** (raccourci Bureau) ou sur **`MonJeu_Client.exe`** dans le dossier d'installation.

#### Hôte de partie (serveur + client)

1. Lancez d'abord **`MonJeu_Serveur.exe`** — une fenêtre console s'ouvre et affiche l'adresse IP locale.
2. Lancez ensuite **`MonJeu_Client.exe`** sur la même machine ou sur une autre.

> **Important :** le serveur doit être lancé **avant** les clients.

---

### 7. Multijoueur en réseau local

Tous les joueurs doivent être connectés **au même réseau local** (même box Wi-Fi ou même switch Ethernet).

| Machine | Action |
|---|---|
| **Hôte** | Lance `MonJeu_Serveur.exe` puis `MonJeu_Client.exe` |
| **Clients** (jusqu'à 4) | Lancent uniquement `MonJeu_Client.exe` |

Le client détecte le serveur **automatiquement** par diffusion UDP — aucune saisie d'adresse IP n'est nécessaire.

#### Limites

- Maximum **4 joueurs** simultanés.
- Si le serveur est plein, le message **«Serveur complet»** s'affiche dans le menu.
- Le jeu ne fonctionne pas en ligne (Internet) — réseau local uniquement.

---

### 8. Menu principal

Au démarrage, le menu principal s'affiche sur un fond illustré.

```
        ╔══════════════════╗
        ║    Z-VILLAGE     ║
        ║                  ║
        ║     [Jouer]      ║
        ║    [Quitter]     ║
        ║                  ║
        ║   VERSION 1.0    ║
        ╚══════════════════╝
```

| Bouton | Action |
|---|---|
| **Jouer** | Recherche le serveur en diffusion UDP, puis se connecte |
| **Quitter** | Ferme le jeu |

Un message de statut en bas du menu indique la progression : *Recherche → Serveur trouvé → Connecté (ID : X)*.

---

### 9. Contrôles

#### Déplacement

| Touche | Action |
|---|---|
| `Z` | Avancer |
| `S` | Reculer |
| `Q` | Aller à gauche |
| `D` | Aller à droite |
| `Espace` | Sauter |
| `Souris` | Orienter la caméra (yaw + pitch) |
| `Molette haut` | Rapprocher la caméra |
| `Molette bas` | Éloigner la caméra |

#### Combat et actions

| Touche | Action |
|---|---|
| `Clic gauche` | Attaquer (poing, couteau ou pistolet selon l'arme active) |
| `Clic droit` | Animation de tir |
| `E` | Animation de coup de poing |
| `Tab` | Changer d'arme (Poings → Couteau → Pistolet → Poings…) |

#### Interface et navigation

| Touche | Action |
|---|---|
| `Entrée` (maintenu) | Interagir avec une zone de téléportation |
| `Pavé num. 1` | Aller directement au **Lobby** |
| `Pavé num. 2` | Aller directement au **Niveau 1 (Forêt)** |
| `Pavé num. 3` | Aller directement au **Niveau 2 (Backroom)** |
| `Échap` | Libérer / recapturer la souris |

> Les touches du pavé numérique nécessitent que **Verr. Num.** soit activé.

---

### 10. Interface de jeu (HUD)

```
 Map : Lobby    1:Lobby  2:niveau1  3:niveau2       Joueurs : 2
 Allons voir dans la maison en face...

                             +

 ████████████████░░░░  PV  80 / 100
 Joueur #1                        X: 0.0  Y: 0.0  Z: 0.0
 ZQSD : déplacer  |  Souris : orienter  |  Molette : zoom  |  Échap : curseur
```

| Élément HUD | Position | Description |
|---|---|---|
| **Map courante** | Haut gauche | Nom de la map active |
| **Raccourcis maps** | Haut gauche (2e ligne) | Pavé numérique → nom de la map |
| **Objectif** | Haut gauche (3e ligne) | Consigne narrative contextuelle |
| **Joueurs sur la map** | Haut droite | Nombre de joueurs sur votre map |
| **Viseur** | Centre | Croix de visée fixe |
| **Barre de vie** | Bas gauche | Verte > 50 %, jaune > 25 %, rouge ≤ 25 % |
| **Points de vie** | Bas gauche | Valeur exacte (X / 100) |
| **ID joueur** | Bas gauche | Numéro attribué par le serveur |
| **Position** | Bas droite | Coordonnées X, Y, Z en temps réel |
| **Notifications** | Centre haut | Messages temporaires (3 secondes) |
| **Sous-titres** | Bas centre | Messages narratifs temporaires |
| **Aide** | Bas | Rappel des contrôles (disparaît après 7 s) |

**Barre de vie des zombies** : chaque zombie affiche une barre flottante au-dessus de lui, visible à courte portée.

---

### 11. Armes

Appuyez sur `Tab` pour cycler entre les trois armes disponibles.

| Arme | Visuel | Mode d'attaque | Portée |
|---|---|---|---|
| **Poings** | Aucun objet visible | Clic gauche : frappe au corps à corps | 3 unités |
| **Couteau** | Couteau en main droite | Clic gauche : estocade | 3 unités |
| **Pistolet** | Pistolet en main droite | Clic gauche : tire une balle | 50 unités |

> La notification **«[Arme] équipé(e)»** s'affiche en bas de l'écran à chaque changement.  
> **L'arme active est visible par tous les joueurs** en temps réel.

---

### 12. Maps et navigation

#### Lobby

Zone de départ, sans danger.

- Tous les joueurs apparaissent ici à la connexion.
- Aucun zombie n'y est présent.
- Sert de point de rassemblement et de retour entre les parties.
- Musique d'ambiance calme.

#### Niveau 1 — Forêt (low poly)

Première zone de combat, éclairage diurne.

- Les zombies apparaissent dès qu'un joueur y entre.
- Brouillard léger bleu-gris.

#### Niveau 2 — Backroom

Deuxième zone de combat, ambiance sombre.

- Les zombies apparaissent dès qu'un joueur y entre.
- Brouillard épais sombre.
- Seule une **lampe portée par votre personnage** éclaire la zone.

#### Zones de téléportation (Lobby)

Des zones de téléportation permettent de rejoindre les niveaux depuis le Lobby.

| Zone | Coordonnées (approx.) | Destination |
|---|---|---|
| Zone 1 | X: -2.4, Y: 20.4 | Niveau 1 — Forêt |
| Zone 2 | X: -19.4, Y: 20.0 | Niveau 2 — Backroom |

**Utilisation :**
1. Approchez-vous de la zone — une notification cyan s'affiche.
2. Maintenez `Entrée` pour vous téléporter.

---

### 13. Système de combat

#### Attaquer un zombie

1. **Positionnez-vous** à moins de **3 unités** du zombie (corps à corps ou couteau).
2. **Orientez-vous** vers lui (champ de 90° de part et d'autre du regard).
3. **Cliquez gauche** — votre personnage frappe, le serveur valide l'attaque.

| Paramètre | Valeur |
|---|---|
| Portée corps à corps | 3 unités |
| Champ de vision requis | 90° |
| Dégâts par coup (poing / couteau) | 25 PV |
| Points de vie d'un zombie | 100 |
| Coups nécessaires pour tuer | 4 |

#### Tir au pistolet

- Cliquez gauche pour tirer une balle.
- La balle se déplace en ligne droite dans la direction du regard.
- Portée maximale : **50 unités**.
- La balle est visible sous forme d'un disque jaune.

#### Dégâts reçus

Les zombies attaquent automatiquement dès qu'ils s'approchent à moins d'**1,5 unité**.

| Paramètre | Valeur |
|---|---|
| Dégâts par attaque zombie | 10 PV |
| Points de vie du joueur | 100 |

---

### 14. Les Zombies

#### Comportement

- Les zombies se déplacent vers le **joueur le plus proche** à une vitesse de **2 unités/s**.
- Animation **«marche»** active pendant le déplacement, **«neutre»** à l'arrêt.
- L'état de chaque zombie (position, points de vie) est géré par le **serveur** et synchronisé sur tous les clients.

#### Cycle de vie

```
Joueur entre sur Niveau 1 ou 2
            │
            ▼
   Serveur spawne les zombies
            │
            ▼
 Zombie se déplace vers le joueur
            │
       ┌────┴────┐
       │         │
   Joueur     Zombie
   frappe     attaque
       │         │
   Zombie     Joueur
   perd PV    perd PV
       │
 Zombie à 0 PV
       │
       ▼
  Supprimé (tous les joueurs voient la mort)
       │
  Tous les zombies morts ?
       │
       ▼
    VICTOIRE
```

---

### 15. Mort et victoire

#### Écran de mort

Si vos points de vie tombent à **0** :

```
    ╔═════════════════╗
    ║  VOUS ÊTES MORT ║
    ║                 ║
    ║   [Rejouer]     ║
    ║ [Retour Lobby]  ║
    ╚═════════════════╝
```

| Bouton | Effet |
|---|---|
| **Rejouer** | Réapparition au spawn de la map, PV = 100 |
| **Retour au Lobby** | Retour en zone sûre, PV = 100 |

#### Écran de victoire

Quand **tous les zombies** du niveau sont éliminés :

```
    ╔═════════════════╗
    ║ NIVEAU TERMINÉ! ║
    ║                 ║
    ║   [Rejouer]     ║
    ║ [Retour Lobby]  ║
    ╚═════════════════╝
```

| Bouton | Effet |
|---|---|
| **Rejouer** | Nouvelle vague de zombies — la partie reprend |
| **Retour au Lobby** | Retour à la zone de départ |

---

### 16. Dépannage

#### Le jeu ne trouve pas de serveur

- Vérifiez que **`MonJeu_Serveur.exe`** est bien lancé sur la machine hôte.
- Vérifiez que les deux machines sont sur le **même réseau local**.
- Exécutez **`Ouvrir_port_5555.bat`** en tant qu'administrateur sur la machine hôte.
- Désactivez temporairement l'antivirus ou ajoutez une exception pour `MonJeu_Serveur.exe`.

#### Message «Serveur complet»

Le serveur accepte au maximum **4 joueurs**. Attendez qu'un joueur se déconnecte ou demandez à l'hôte de redémarrer le serveur.

#### Les zombies n'apparaissent pas

Les zombies ne spawnent que sur les maps de combat (Niveau 1 et Niveau 2). Depuis le Lobby, utilisez une zone de téléportation ou le pavé numérique.

#### La souris est bloquée dans la fenêtre

Appuyez sur `Échap` pour libérer le curseur. Rappuyez sur `Échap` pour le recapturer.

#### Le jeu est lent ou les FPS sont faibles

- Vérifiez que votre carte graphique est compatible **OpenGL 2.0**.
- Fermez les applications en arrière-plan.
- Vérifiez la présence du journal d'erreur : `%APPDATA%\MonJeu\output.log`.

#### Les modèles apparaissent blancs ou plats

La carte graphique ne supporte pas le rendu utilisé. Vérifiez les pilotes graphiques.

#### Fichier journal d'erreur

En cas de plantage, consultez :

```
%APPDATA%\MonJeu\output.log
```

Ce fichier contient les erreurs Panda3D et les messages internes du jeu.

---

*Z-Village v1.0 — Manuel d'installation et d'utilisation*
