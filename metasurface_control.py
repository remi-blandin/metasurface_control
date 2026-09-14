import serial
import serial.tools.list_ports
import time
import numpy as np
import random
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import sys

__all__ = ["metasurface"]

class metasurface:
    
    """A class to communicate with a metasurface easily"""
    
    def __init__(self, PORT = None, BAUD = 1000000, virtual=False):
        
        if not(virtual):
            if PORT is None:
                self.PORT = self.find_arduino_port()
                if self.PORT is None:
    
                    sys.exit("Error: No Arduino found. \
                             Check USB connection and try again.")
                             
            else: 
                self.PORT = PORT
        
        self.BAUD = BAUD
        
        self.nb_cells = 96
        
        # this is the mapping between the indexes of pins of the connector and 
        # the cells of the metasurface
        self.idx_map = [1 , 0, 3, 2, 5, 4, 7, 6, 9, 8,11,10,
                        16,17,12,15,14,13,19,18,23,20,21,22,
                        25,24,27,26,29,28,31,30,33,32,35,34,
                        40,41,36,39,38,37,43,42,47,44,45,46,
                        49,48,51,50,53,52,55,54,57,56,59,58,
                        64,65,60,63,62,61,67,66,71,68,69,70,
                        73,72,75,74,77,76,79,78,81,80,83,82,
                        88,89,84,87,86,85,91,90,95,92,93,94]
                        
        self.idx_shift_next = np.array([
                        [6, 7, 4, 5, 2, 3, 0, 1],
                        [15, 16, 17, 14, 10, 11, 8, 9],
                        [20, 23, 22, 21, 18, 19, 13, 12],
                        [30, 31, 28, 29, 26, 27, 24, 25],
                        [39, 40, 41, 38, 34, 35, 32, 33],
                        [44, 47, 46, 45, 42, 43, 37, 36],
                        [54, 55, 52, 53, 50, 51, 48, 49],
                        [63, 64, 65, 62, 58, 59, 56, 57],
                        [68, 71, 70, 69, 66, 67, 61, 60],
                        [78, 79, 76, 77, 74, 75, 72, 73],
                        [87, 88, 89, 86, 82, 83, 80, 81],
                        [92, 95, 94, 93, 90, 91, 85, 84]
        ])
        
        self.idx_shift_next_new = self.idx_shift_next[:,1:].flatten()
        self.idx_shift_next_prev = self.idx_shift_next[:,:-1].flatten()
        
        self.idx_order_shift = np.fliplr(self.idx_shift_next).flatten()
        self.idx_new = self.idx_shift_next[:, 0]
        
        if not(virtual):
            self.ser = serial.Serial(self.PORT, BAUD)
            time.sleep(2)  
            
            self.set_config([False] * self.nb_cells)
            self.ser.reset_input_buffer()
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def find_arduino_port(self):
        """Auto-detect Arduino serial port."""
        # Known Arduino USB vendor IDs
        ARDUINO_HWIDS = [
            "2341:",   # Arduino LLC
            "1A86:",   # CH340 chip (common on cheap Arduino clones)
            "0403:",   # FTDI chip (older Arduinos)
            "10C4:",   # CP210x chip (some clones)
        ]
    
        ports = serial.tools.list_ports.comports()
        
        for port in ports:
            hwid = port.hwid.upper()
            if any(vid in hwid for vid in ARDUINO_HWIDS):
                print(f"Found Arduino on {port.device} — {port.description}")
                return port.device
    
        return None
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def check_configs_format(self, configs):
    
        """Check if the configurations are placed in a list, and if not correct it"""
        
        # check if the list is the config instead of a list of configs
        if isinstance(configs, list):
            if not isinstance(configs[0], (list, np.ndarray)):
                configs = [np.array(configs)]
            
        elif isinstance(configs, np.ndarray):
            # if it is an array containing just one configuration
            if  configs.shape == (self.nb_cells,):
                configs = [configs]
            elif configs.ndim == 2 and configs.shape[0] == self.nb_cells:
                configs = configs.T.tolist()
            elif configs.ndim == 2  and configs.shape[1] == self.nb_cells:
                configs = configs.tolist()
        else:
            raise ValueError("Invalid format for configs")
                
        return configs

#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def set_config(self, config):
        
        if len(config) != self.nb_cells:
            raise ValueError("Need 96 states")
            
        # reorder the elements of the configuration according to the cell 
        # to pin map
        self.config = config

        config_pin_ordered = [False] * self.nb_cells
        cnt = 0
        for i in self.idx_map:
            config_pin_ordered[i] = self.config[cnt]
            cnt = cnt + 1
        
        self.config_pin_ordered = config_pin_ordered
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def plot_config(self, fig=None, ax=None):
        
        conf = np.array(self.config).reshape((8, 12))
        
        if (fig == None) or (ax == None):        
            fig = plt.figure()    
            ax = fig.add_subplot(111)
        
        ax.imshow(conf)
        plt.show(block=False)
        
        return fig, ax
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def send_configuration(self, configs=None, print_messages = False, 
        loop = False):
        
        configs = self.check_configs_format(configs)
        
        # it is necessary to take the opposit of loop so that the condition 
        # of not breaking the loop is sent to the Arduino
        bytes_to_send = [not(loop), len(configs)]
        
        for config in configs:
        
            self.set_config(config)
        
            for reg in range(12):

                byte = 0
                for bit in range(8):

                    if self.config_pin_ordered[reg*8 + bit]:
                        byte |= (1 << (7-bit))

                bytes_to_send.append(byte)
                
        
            
        self.ser.write(bytearray(bytes_to_send))
        
        ack = self.ser.read(1)

        if ack != b'\x06':
            raise RuntimeError("Invalid ACK")
    
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def send_uniform_config(self, state=False):
        
        config = [state] * self.nb_cells
        return(self.send_configuration(config))
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def send_random_config(self, print_messages=False):
        
        config = [random.choice([True, False]) for _ in range(self.nb_cells)]
        return(self.send_configuration(config, print_messages=print_messages))
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def save_config(self, file_name):
    
        np.save(file_name, np.array(self.config))
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def set_config_from_file(self, file_name, print_messages=False):
    
        cfg = np.load(file_name)
        config = list(cfg)
        return(self.send_configuration(config, print_messages=print_messages))
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def intermediate_configs(self, configs, plot=False):
    
        configs = self.check_configs_format(configs)
        
        nb_configs = len(configs)
        
        last_config = self.config
        all_config_interm = np.array([[False]*(nb_configs*8+1)]*self.nb_cells)
        all_config_interm[:,0] = last_config
        
        for idx, config in enumerate(configs):
        
            config = np.array(config)
        
            # calculate in which order the elements are sent to the shift registers
            order_shift_reg = np.reshape(config[self.idx_order_shift], (12, 8))
            
            configs_interm = np.array([[False]*9]*self.nb_cells)
            configs_interm[:,0] = last_config
            
            for n in range(8):
                # shift the indexes
                configs_interm[self.idx_shift_next_new, n+1] = \
                    configs_interm[self.idx_shift_next_prev, n]
                    
                configs_interm[self.idx_new, n+1] = order_shift_reg[:,n]
                
            last_config = configs_interm[:,-1]
            all_config_interm[:,(1 + idx * 8):(1 + (idx+1) * 8)] = configs_interm[:,1:]
                
            if plot:
                
                # --- Split into 9 column arrays and reshape each to (8, 12) ---
                columns = [configs_interm[:, i].reshape(8, 12) for i in range(9)]
                
                titles = ["Initial config"] + [f"Step {i}" for i in range(1, 9)]
                
                # Colormap: background color for False, accent for True
                cmap = mcolors.ListedColormap(["#e8e8e8", "#2d6a9f"])  # light grey / steel blue

         
                fig, axes = plt.subplots(3, 3, figsize=(10, 8))
                fig.patch.set_facecolor("#f5f5f5")
                 
                for ax, data, title in zip(axes.flat, columns, titles):
                    ax.imshow(data, cmap=cmap, interpolation="nearest", 
                              vmin=0, vmax=1)
                    ax.set_title(title, fontsize=10, fontweight="bold", pad=6)
                    
                    # Grid lines between cells
                    ax.set_xticks(np.arange(-0.5, data.shape[1], 1), minor=True)
                    ax.set_yticks(np.arange(-0.5, data.shape[0], 1), minor=True)
                    ax.grid(which="minor", color="black", linewidth=0.8)
                    ax.tick_params(which="both", bottom=False, left=False,
                                   labelbottom=False, labelleft=False)

                 
                plt.suptitle("Boolean Array States", fontsize=13, 
                             fontweight="bold", y=1.01)
                plt.tight_layout()
                # plt.savefig("bool_array_visualization.png", dpi=150, bbox_inches="tight",
                # facecolor=fig.get_facecolor())

                plt.show(block=False)

        return all_config_interm
        
#- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

    def optimize(self, cost_function, device, nb_repeat=1, print_cost=True,
        plot_progression=True):
        
        # optimize the metasurface configuration to maximize the cost returned
        # by the cost function given as argument
        
        config = [False] * self.nb_cells
        self.send_configuration(config)
            
        cost = np.zeros(self.nb_cells * nb_repeat + 1)
        cost[0] = cost_function(device)
        if print_cost:
            print("It 0, cost: " + str(cost[0]))
        max_cost = cost[0]

        for r in range(0, nb_repeat):
            for idx in range(0,self.nb_cells):
                
                idx_it = r * self.nb_cells + idx + 1
                
                config[idx] = not(config[idx])
                self.send_configuration(config)
                
                cost[idx_it] = cost_function(device)
                if print_cost:
                    print("It " + str(idx_it) + \
                          ", cost: " + \
                              str(cost[idx_it]))
                
                if cost[idx_it] < max_cost:
                    config[idx] = not(config[idx])
                    self.send_configuration(config)
                else:
                    max_cost = cost[idx_it]

        if plot_progression:
            plt.figure()
            plt.plot(cost)
            plt.xlabel('Iteration number')
            plt.ylabel('Cost function')
            plt.savefig('cost_function.png')
            plt.show(block=False)
