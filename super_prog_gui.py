#!/usr/bin/env python3
"""
SUPER_PROG GUI - ESP32 Flash Tool with Graphical Interface
Easy-to-use GUI for flashing ESP32 devices
"""

import sys
import os
import threading
from pathlib import Path
from typing import Optional

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
except ImportError:
    print("Error: tkinter not installed")
    sys.exit(1)

try:
    import serial
    import serial.tools.list_ports
    import esptool
except ImportError:
    print("Error: Required packages not installed. Run: pip install -r requirements.txt")
    sys.exit(1)


class SUPER_PROG_GUI:
    """GUI for SUPER_PROG ESP32 Flash Tool"""
    
    VERSION = "1.0.0"
    
    def __init__(self, root):
        self.root = root
        self.root.title(f"SUPER_PROG - ESP32 Flash Tool v{self.VERSION}")
        self.root.geometry("800x700")
        self.root.resizable(True, True)
        
        # Set style
        style = ttk.Style()
        style.theme_use('clam')
        
        self.selected_firmware = None
        self.is_flashing = False
        self.flasher = None
        
        self.create_widgets()
        self.refresh_ports()
    
    def create_widgets(self):
        """Create GUI widgets"""
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="🚀 SUPER_PROG - ESP32 Flash Tool", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=10)
        
        # ===== PORT SELECTION =====
        port_frame = ttk.LabelFrame(main_frame, text="Serial Port Selection", padding="10")
        port_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(port_frame, text="Select Port:").grid(row=0, column=0, sticky=tk.W)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(port_frame, textvariable=self.port_var, 
                                       state="readonly", width=30)
        self.port_combo.grid(row=0, column=1, padx=5)
        
        refresh_btn = ttk.Button(port_frame, text="🔄 Refresh Ports", 
                                 command=self.refresh_ports)
        refresh_btn.grid(row=0, column=2, padx=5)
        
        # Baud rate
        ttk.Label(port_frame, text="Baud Rate:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.baud_var = tk.StringVar(value="115200")
        baud_combo = ttk.Combobox(port_frame, textvariable=self.baud_var, 
                                  values=["115200", "230400", "460800", "921600"],
                                  state="readonly", width=15)
        baud_combo.grid(row=1, column=1, sticky=tk.W, padx=5)
        
        # ===== FIRMWARE SELECTION =====
        fw_frame = ttk.LabelFrame(main_frame, text="Firmware Selection", padding="10")
        fw_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(fw_frame, text="Firmware File:").grid(row=0, column=0, sticky=tk.W)
        self.fw_label = ttk.Label(fw_frame, text="No file selected", foreground="red")
        self.fw_label.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        browse_btn = ttk.Button(fw_frame, text="📁 Browse", command=self.select_firmware)
        browse_btn.grid(row=0, column=2, padx=5)
        
        # Flash offset
        ttk.Label(fw_frame, text="Flash Offset:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.offset_var = tk.StringVar(value="0x1000")
        offset_entry = ttk.Entry(fw_frame, textvariable=self.offset_var, width=20)
        offset_entry.grid(row=1, column=1, sticky=tk.W, padx=5)
        ttk.Label(fw_frame, text="(hex format)", foreground="gray").grid(row=1, column=2, sticky=tk.W)
        
        # ===== ACTION BUTTONS =====
        action_frame = ttk.LabelFrame(main_frame, text="Actions", padding="10")
        action_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        flash_btn = ttk.Button(action_frame, text="⚡ Flash Firmware", 
                              command=self.flash_firmware)
        flash_btn.grid(row=0, column=0, padx=5, pady=5, sticky=(tk.W, tk.E))
        action_frame.columnconfigure(0, weight=1)
        
        erase_btn = ttk.Button(action_frame, text="🗑️  Erase Flash", 
                              command=self.erase_flash)
        erase_btn.grid(row=0, column=1, padx=5, pady=5, sticky=(tk.W, tk.E))
        action_frame.columnconfigure(1, weight=1)
        
        # ===== INFO BUTTONS =====
        info_frame = ttk.LabelFrame(main_frame, text="Device Information", padding="10")
        info_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        mac_btn = ttk.Button(info_frame, text="📍 Read MAC", command=self.read_mac)
        mac_btn.grid(row=0, column=0, padx=5, pady=5, sticky=(tk.W, tk.E))
        info_frame.columnconfigure(0, weight=1)
        
        chip_btn = ttk.Button(info_frame, text="📊 Chip Info", command=self.read_chip_info)
        chip_btn.grid(row=0, column=1, padx=5, pady=5, sticky=(tk.W, tk.E))
        info_frame.columnconfigure(1, weight=1)
        
        detect_btn = ttk.Button(info_frame, text="🔍 Detect Device", 
                               command=self.detect_device)
        detect_btn.grid(row=0, column=2, padx=5, pady=5, sticky=(tk.W, tk.E))
        info_frame.columnconfigure(2, weight=1)
        
        # ===== PROGRESS =====
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding="10")
        progress_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        self.progress = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.progress.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E))
        progress_frame.columnconfigure(0, weight=1)
        
        self.status_label = ttk.Label(progress_frame, text="Ready", foreground="green")
        self.status_label.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # ===== LOG OUTPUT =====
        log_frame = ttk.LabelFrame(main_frame, text="Log Output", padding="10")
        log_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, width=80, 
                                                   state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Clear log button
        clear_btn = ttk.Button(log_frame, text="Clear Log", command=self.clear_log)
        clear_btn.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(6, weight=1)
    
    def refresh_ports(self):
        """Refresh available serial ports"""
        ports = []
        for port, desc, hwid in serial.tools.list_ports.comports():
            ports.append(f"{port} - {desc}")
        
        self.port_combo['values'] = ports
        if ports:
            self.port_combo.current(0)
            self.log(f"✅ Found {len(ports)} port(s)")
        else:
            self.log("⚠️  No serial ports found!")
    
    def select_firmware(self):
        """Open file dialog to select firmware"""
        filename = filedialog.askopenfilename(
            title="Select Firmware Binary",
            filetypes=[("Binary files", "*.bin"), ("All files", "*.*")]
        )
        
        if filename:
            self.selected_firmware = filename
            self.fw_label.config(text=Path(filename).name, foreground="green")
            self.log(f"📝 Firmware selected: {Path(filename).name}")
    
    def get_port(self) -> Optional[str]:
        """Get selected port"""
        port_str = self.port_var.get()
        if not port_str:
            messagebox.showerror("Error", "Please select a serial port!")
            return None
        return port_str.split(" - ")[0]
    
    def log(self, message: str):
        """Add message to log"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.root.update_idletasks()
    
    def clear_log(self):
        """Clear log output"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def update_status(self, message: str, color: str = "blue"):
        """Update status label"""
        self.status_label.config(text=message, foreground=color)
        self.root.update_idletasks()
    
    def flash_firmware(self):
        """Flash firmware to ESP32"""
        if self.is_flashing:
            messagebox.showwarning("Warning", "Flashing already in progress!")
            return
        
        if not self.selected_firmware:
            messagebox.showerror("Error", "Please select a firmware file!")
            return
        
        port = self.get_port()
        if not port:
            return
        
        # Run in separate thread to prevent GUI freeze
        thread = threading.Thread(target=self._flash_firmware_thread, args=(port,))
        thread.start()
    
    def _flash_firmware_thread(self, port: str):
        """Thread for flashing firmware"""
        self.is_flashing = True
        self.progress.start()
        self.update_status("⏳ Flashing in progress...", "orange")
        
        try:
            baud_rate = int(self.baud_var.get())
            offset = int(self.offset_var.get(), 0)
            
            self.log(f"\n🚀 Starting flash process...")
            self.log(f"📍 Port: {port}")
            self.log(f"🔧 Baud rate: {baud_rate}")
            self.log(f"📝 Firmware: {Path(self.selected_firmware).name}")
            self.log(f"📊 Offset: 0x{offset:x}")
            
            # Create flasher
            self.flasher = esptool.Flasher([port], baud=baud_rate, verify=True)
            self.log("🔌 Connecting to ESP32...")
            self.flasher.connect()
            self.log("✅ Connected!")
            
            # Read firmware
            with open(self.selected_firmware, 'rb') as f:
                firmware_data = f.read()
            self.log(f"📦 Firmware size: {len(firmware_data)} bytes")
            
            # Flash
            self.log("⚡ Writing to flash...")
            self.flasher.write_flash(
                {offset: firmware_data},
                flash_mode='dio',
                flash_freq='40m',
                flash_size='keep'
            )
            
            self.log("✅ Flashing completed successfully!")
            self.update_status("✅ Flashing successful!", "green")
            messagebox.showinfo("Success", "Firmware flashed successfully!")
            
        except Exception as e:
            self.log(f"❌ Error: {str(e)}")
            self.update_status("❌ Flashing failed!", "red")
            messagebox.showerror("Error", f"Flashing failed:\n{str(e)}")
        
        finally:
            try:
                if self.flasher:
                    self.flasher._port.close()
            except:
                pass
            self.progress.stop()
            self.is_flashing = False
    
    def erase_flash(self):
        """Erase ESP32 flash"""
        if not messagebox.askyesno("Confirm", "Erase entire flash memory?"):
            return
        
        port = self.get_port()
        if not port:
            return
        
        thread = threading.Thread(target=self._erase_flash_thread, args=(port,))
        thread.start()
    
    def _erase_flash_thread(self, port: str):
        """Thread for erasing flash"""
        self.progress.start()
        self.update_status("⏳ Erasing flash...", "orange")
        
        try:
            baud_rate = int(self.baud_var.get())
            self.log(f"\n🗑️  Erasing entire flash on {port}...")
            
            flasher = esptool.Flasher([port], baud=baud_rate)
            flasher.connect()
            self.log("✅ Connected!")
            
            self.log("⏳ Erasing...")
            flasher.erase_flash()
            
            self.log("✅ Flash erased successfully!")
            self.update_status("✅ Erase successful!", "green")
            messagebox.showinfo("Success", "Flash erased successfully!")
            
        except Exception as e:
            self.log(f"❌ Error: {str(e)}")
            self.update_status("❌ Erase failed!", "red")
            messagebox.showerror("Error", f"Erase failed:\n{str(e)}")
        
        finally:
            try:
                flasher._port.close()
            except:
                pass
            self.progress.stop()
    
    def read_mac(self):
        """Read MAC address"""
        port = self.get_port()
        if not port:
            return
        
        thread = threading.Thread(target=self._read_mac_thread, args=(port,))
        thread.start()
    
    def _read_mac_thread(self, port: str):
        """Thread for reading MAC"""
        self.progress.start()
        
        try:
            baud_rate = int(self.baud_var.get())
            self.log(f"\n📍 Reading MAC address from {port}...")
            
            flasher = esptool.Flasher([port], baud=baud_rate)
            flasher.connect()
            mac = flasher.read_mac()
            
            self.log(f"✅ MAC Address: {mac}")
            self.update_status(f"MAC: {mac}", "green")
            
        except Exception as e:
            self.log(f"❌ Error: {str(e)}")
            self.update_status("❌ Failed to read MAC", "red")
        
        finally:
            try:
                flasher._port.close()
            except:
                pass
            self.progress.stop()
    
    def read_chip_info(self):
        """Read chip information"""
        port = self.get_port()
        if not port:
            return
        
        thread = threading.Thread(target=self._read_chip_info_thread, args=(port,))
        thread.start()
    
    def _read_chip_info_thread(self, port: str):
        """Thread for reading chip info"""
        self.progress.start()
        
        try:
            baud_rate = int(self.baud_var.get())
            self.log(f"\n📊 Reading chip information from {port}...")
            
            flasher = esptool.Flasher([port], baud=baud_rate)
            flasher.connect()
            chip_info = flasher.chip
            
            self.log(f"✅ Chip: {chip_info}")
            self.update_status(f"Chip: {chip_info}", "green")
            
        except Exception as e:
            self.log(f"❌ Error: {str(e)}")
            self.update_status("❌ Failed to read chip info", "red")
        
        finally:
            try:
                flasher._port.close()
            except:
                pass
            self.progress.stop()
    
    def detect_device(self):
        """Detect connected device"""
        port = self.get_port()
        if not port:
            return
        
        thread = threading.Thread(target=self._detect_device_thread, args=(port,))
        thread.start()
    
    def _detect_device_thread(self, port: str):
        """Thread for detecting device"""
        self.progress.start()
        self.update_status("🔍 Detecting device...", "blue")
        
        try:
            baud_rate = int(self.baud_var.get())
            
            ser = serial.Serial(port, baud_rate, timeout=1)
            ser.close()
            
            self.log(f"\n✅ Device detected on {port}")
            self.update_status(f"Device detected on {port}", "green")
            messagebox.showinfo("Success", f"Device detected on {port}")
            
        except Exception as e:
            self.log(f"❌ No device found: {str(e)}")
            self.update_status("❌ No device detected", "red")
            messagebox.showerror("Error", f"No device found:\n{str(e)}")
        
        finally:
            self.progress.stop()


def main():
    root = tk.Tk()
    app = SUPER_PROG_GUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
