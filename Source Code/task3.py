import time
import board
import adafruit_dht
import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt
 
sensor = adafruit_dht.DHT11(board.D4)
 
MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_TOPIC = "ecopod/data"
last_upload = time.time()
 
L1 = 6
L2 = 13
L3 = 19
L4 = 26
 
C1 = 5
C2 = 16
C3 = 20
C4 = 21  
 
led = 14
motor = 12
 
GPIO.setmode(GPIO.BCM)
 
GPIO.setup(L1, GPIO.OUT)
GPIO.setup(L2, GPIO.OUT)
GPIO.setup(L3, GPIO.OUT)
GPIO.setup(L4, GPIO.OUT)
 
GPIO.setup(C1, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(C2, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(C3, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(C4, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)  
 
GPIO.setup(led, GPIO.OUT)
GPIO.setup(motor, GPIO.OUT)
pwm = GPIO.PWM(motor, 50)
pwm.start(0)
 
code = ""
 
def readLine(line, characters):
    GPIO.output(line, GPIO.HIGH)
    if GPIO.input(C1):
        process_key(characters[0])
    if GPIO.input(C2):
        process_key(characters[1])
    if GPIO.input(C3):
        process_key(characters[2])
    if GPIO.input(C4):
        process_key(characters[3])
    GPIO.output(line, GPIO.LOW)
    time.sleep(0.4)
 
def process_key(key):
    global code
    print("Key Pressed:", key)
    if key == "A":
        GPIO.output(led, GPIO.HIGH)
    
    elif key == "B":
        GPIO.output(led, GPIO.LOW)
    
 
    if key == "0":
        print("Open the ventilation flap")
        pwm.ChangeDutyCycle(7)
        
 
    if key == "1":
        print("Close the ventilation flap")
        pwm.ChangeDutyCycle(3)
        
 
    code += key
    if code == "*358#":
        GPIO.output(led, GPIO.LOW)
        pwm.stop()
        print("Shutdown triggered from keypad")
        code = ""
    else:
        if len(code) >= 5:
            print("Wrong shutdown code")
            code = ""
    time.sleep(0.5)
   



def on_connect(client, userdata, flags, rc):
    print("Connected to MQTT Broker")
    client.subscribe(MQTT_TOPIC)
 
def on_message(client, userdata, msg):
    command = msg.payload.decode()
    print("Received message:", command)
 
    if command == "*358#":
        GPIO.output(led, GPIO.LOW)
        pwm.stop()
        print("Shutdown triggered from MQTT")
 
    
    if command.startswith("HUMIDITY="):
        value = int(command[9:])  
        if value > 60:
            GPIO.output(led, GPIO.HIGH)
            print("Humidity high LED turned ON")
        elif value < 40:
            GPIO.output(led, GPIO.LOW)
            print("Humidity low LED turned OFF")
 
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()
 
try:
    while True:
        try:
            temp = sensor.temperature
            humidity = sensor.humidity
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            print(timestamp)
            print("Temp:", temp, "°C")
            print("Humidity:", humidity, "%")
 
            
            if temp > 28:
                print("Open the ventilation flap")
                pwm.ChangeDutyCycle(7)
            elif temp < 22:
                print("Close the ventilation flap")
                pwm.ChangeDutyCycle(3)
 
            
            if time.time() - last_upload >= 20:
                payload = f"{timestamp} | Temp: {temp}°C | Humidity: {humidity}%"
                client.publish(MQTT_TOPIC, payload)
                last_upload = time.time()
 
            readLine(L1, ["1", "2", "3", "A"])
            readLine(L2, ["4", "5", "6", "B"])
            readLine(L3, ["7", "8", "9", "C"])
            readLine(L4, ["*", "0", "#", "D"])
 
        except RuntimeError as e:
            print(e.args[0])
 
except KeyboardInterrupt:
    pwm.stop()
    GPIO.cleanup()
    print("Stopped")


