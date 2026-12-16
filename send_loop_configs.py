from metasurface_control import *

ms = metasurface()

configs_true = [True]*96
configs_false = [False]*96

configs = [configs_true, configs_false]

ms.send_configuration(configs, loop=True)
