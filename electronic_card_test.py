import serial
import time
from metasurface_control import *

ms = metasurface()

def send_configuration(config):

    ms.send_configuration(config)

# Example interactive loop
while True:

    cmd = input("Enter LED index (0-95): ")

    if cmd == "q":
        break

    if ((cmd == "f") or (cmd=="00")):
        config = [False]*96
    elif cmd == "t":
        config = [True]*96
    elif cmd == "ft":
        # generate alternated false and true
        config = [True]*96
        for i in range(96):
            if i % 2 == 0:
                config[i] = False
    elif cmd == "tf":
        # generate alternated true and false
        config = [False]*96
        for i in range(96):
            if i % 2 == 0:
                config[i] = True
                
    # sends a serie of configurations alternating False and True                
    elif cmd == "s":
        
        config1 = [False]*96
        for i in range(96):
            if i % 2 == 0:
                config1[i] = True
                
        config2 = [True]*96
        for i in range(96):
            if i % 2 == 0:
                config2[i] = False
                
        send_configuration(config1)
        send_configuration(config2)
        send_configuration(config1)
        send_configuration(config2)
        
        config = config1
                
    else:
        idx = int(cmd)

        config = [False]*96
        config[idx] = True

    send_configuration(config)

# close metasurface
ms.ser.close()
