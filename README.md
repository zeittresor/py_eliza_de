# py_eliza_de
Moderne deutsche Neufassung des historischen ELIZA Programms von Joseph Weizenbaum mit Unterstützung durch LLMs

<img width="904" height="637" alt="eliza-de" src="https://github.com/user-attachments/assets/ffe88648-2619-4d88-ac14-052eebcd07c5" />

Installation:
1. Alle Dateien herunterladen und in ein Verzeichnis legen, zb. "py_eliza_de_v2_7_0"
2. In dem Verzeichnis finden sich mehrere ausführbare Batch Dateien (sowohl für Windows als auch für Linux), bitte zunächst (ausgegangen davon das der Anwender Windows verwendet) die Datei "installiere_mich.bat" starten.
   
   -> Die Installation erfolgt vollautomatisch und sollte alle erforderlichen Dateien herunterladen und / oder aktualisieren.
   
   Bitte beachten das die Installation bei der ersten Ausführung recht lange dauern kann da hierbei nicht nur die erforderlichen
   Bibliotheken herunter geladen werden sondern zusätzlich noch die beiden Modelle welche den Support für das "klassische" ELIZA bieten sollen. ca. 8 GB insgesamt.
   
   Es handelt sich dabei um die LLM Modelle Qwen/Qwen2.5-1.5B-Instruct und microsoft/Phi-3.5-mini-instruct als Fallback Lösung, sofern kein LLM Model
   vorhanden ist wird ausschliesslich das klassische Eliza verwendet allerdings unter der zusätzlichen Verwendung von Synonymen welche dann zufällig
   verwendet werden.

Das Hauptprogramm wird bei der Installation einmalig automatisch gestartet mit einem Log Parameter damit Fehler in eine Datei unterhalb des "log" genannten
Unterverzeichnisses gespeichert werden (dies hilft ggf. bei Fehlersuche wenn irgend etwas nicht klappt).

Das Programm selbst läßt sich nach der Installation auch direkt aufrufen über die Batch Datei "starte_chatbot.bat". Es benötigt etwas Zeit bis es gestartet ist.

Normalerweise ist Qwen voreingestellt, die Antworten der LLM benötigen ein bisschen Zeit und werden dann sowohl angezeigt als auch vorgelesen mit der Sprachausgabe.

Bekannte Probleme an denen gearbeitet wird:
-> Längere Ladezeiten
-> Modelwechsel per Pulldown Menu friert die App ein bis das neue Model geladen wurde (allerdings nicht sofern man lediglich auf "ELIZA (DE)" wechselt, da dies eingebaut und kein LLM ist.
-> Diverse Bugfixes

Das Programm / Die Installation muß nicht mit Admin Rechten ausgeführt werden (kann aber natürlich wenn man möchte). Modelle und alles was das Programm so benötigt
werden in Unterverzeichnissen gespeichert. PS: Das Installationsscript löscht bei jedem start das VENV Verzeichnis, das hat den Hintergrund das falls man die Daten
des Verzeichnisses durch eine neue Version überschreibt es nicht zu Fehlern mit Shebang Verzeichnisverweisen kommen sollte.
