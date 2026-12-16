Smart City MQTT Project
We simulate street poles that send sensor readings over MQTT to a central monitor using Python (paho-mqtt) and a Mosquitto broker
The monitor can also send lighting commands back to the poles and notice when a pole goes offline


((((note every statement between double qutation is command))))
install Eclipse Mosquitto MQTT broker 
"winget install EclipseFoundation.Mosquitto"

add mosquitto to path
"[Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\Program Files\mosquitto", "User")"
after executing this command close vs code and open it again

create a virtual Environment
"python -m venv venv"
and use it
"source venv/bin/activate"

install paho-mqtt library
"pip install paho-mqtt"
you can also install it using requirements.txt file, it is better when I have to install a lot of libraries,
so all required libraries and their version add to the file and it will be installed smoothly by one installing command
"pip install -r requirements.txt"

run the broker
"mosquitto -c mosquitto.conf -v"










