@echo off
echo Ouverture du port 5555 (TCP et UDP) dans le pare-feu Windows...

:: Ajout de la règle pour le trafic entrant TCP
netsh advfirewall firewall add rule name="Ouverture Port 5555 TCP" dir=in action=allow protocol=TCP localport=5555

:: Ajout de la règle pour le trafic entrant UDP
netsh advfirewall firewall add rule name="Ouverture Port 5555 UDP" dir=in action=allow protocol=UDP localport=5555

echo.
echo Les regles ont ete ajoutees au pare-feu avec succes !
pause