#!/usr/bin/env python3
"""
SUPER_PROG - ESP32 Flash Tool
A simple and powerful tool to flash ESP32 devices from your PC
"""

import sys
import os
import argparse
import serial
import time
from pathlib import Path
from typing import Optional, Tuple

try:
    import esptool
except ImportError:
    print("Error: esptool not installed. Run: pip install -r requirements.txt")
    sys.exit(1)


class SUPER_PROG:
    """ESP32 Flash Tool"""
    
    VERSION = "1.0.0"
    
    def __init__(self, port: str, baud_rate: int = 115200):
        """
        Initialize SUPER_PROG
        
        Args:
            port: Serial port (e.g., COM3, /dev/ttyUSB0)
            baud_rate: Baud rate for communication
        """
        self.port = port
        self.baud_rate = baud_rate
        self.esp = None
        
    def connect(self) -> bool:
        """Connect to ESP32 device"""
        try:
            print(f"🔌 Connecting to ESP32 on {self.port}...")
            self.esp = esptool.ESP32ROM(
                esptool.get_default_connected_device(
                    esptool.Flasher([self.port], baud=self.baud_rate)
                )
            )
            print("✅ Connected successfully!")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def detect_device(self) -> Optional[Tuple[str, str]]:
        """Detect ESP32 device info"""
        try:
            print("🔍 Detecting ESP32 device...")
            try:
                # Try to open serial port to detect device
                ser = serial.Serial(self.port, self.baud_rate, timeout=1)
                ser.close()
                print(f"✅ Device detected on port: {self.port}")
                return (self.port, "ESP32")
            except Exception as e:
                print(f"❌ Device detection failed: {e}")
                return None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def flash_binary(self, firmware_path: str, offset: int = 0x1000) -> bool:
        """
        Flash binary file to ESP32
        
        Args:
            firmware_path: Path to firmware binary file
            offset: Flash offset address (default: 0x1000)
            
        Returns:
            True if successful, False otherwise
        """
        firmware_file = Path(firmware_path)
        
        if not firmware_file.exists():
            print(f"❌ Firmware file not found: {firmware_path}")
            return False
        
        if not firmware_file.suffix == '.bin':
            print(f"⚠️  Warning: File extension is not .bin")
        
        try:
            print(f"\n📝 Firmware: {firmware_file.name}")
            print(f"📍 Offset: 0x{offset:x}")
            print(f"💾 File size: {firmware_file.stat().st_size} bytes")
            print("\n⏳ Flashing in progress...")
            
            # Create flasher instance
            flasher = esptool.Flasher(
                [self.port],
                baud=self.baud_rate,
                verify=True
            )
            
            # Connect
            flasher.connect()
            
            # Read firmware
            with open(firmware_file, 'rb') as f:
                firmware_data = f.read()
            
            # Flash
            flasher.write_flash(
                {offset: firmware_data},
                flash_mode='dio',
                flash_freq='40m',
                flash_size='keep'
            )
            
            print("✅ Flashing completed successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Flashing failed: {e}")
            return False
        finally:
            if flasher:
                flasher._port.close()
    
    def erase_flash(self) -> bool:
        """Erase entire flash memory"""
        try:
            print("⚠️  Erasing entire flash...")
            flasher = esptool.Flasher([self.port], baud=self.baud_rate)
            flasher.connect()
            flasher.erase_flash()
            print("✅ Flash erased successfully!")
            return True
        except Exception as e:
            print(f"❌ Erase failed: {e}")
            return False
        finally:
            if flasher:
                flasher._port.close()
    
    def read_mac(self) -> Optional[str]:
        """Read MAC address from ESP32"""
        try:
            print("📍 Reading MAC address...")
            flasher = esptool.Flasher([self.port], baud=self.baud_rate)
            flasher.connect()
            mac = flasher.read_mac()
            print(f"✅ MAC Address: {mac}")
            return mac
        except Exception as e:
            print(f"❌ Failed to read MAC: {e}")
            return None
        finally:
            if flasher:
                flasher._port.close()
    
    def get_chip_info(self) -> bool:
        """Get ESP32 chip information"""
        try:
            print("📊 Reading chip info...")
            flasher = esptool.Flasher([self.port], baud=self.baud_rate)
            flasher.connect()
            chip_info = flasher.chip
            print(f"✅ Chip: {chip_info}")
            return True
        except Exception as e:
            print(f"❌ Failed to read chip info: {e}")
            return False
        finally:
            if flasher:
                flasher._port.close()


def list_ports() -> list:
    """List all available serial ports"""
    import serial.tools.list_ports
    ports = []
    for port, desc, hwid in serial.tools.list_ports.comports():
        ports.append((port, desc, hwid))
    return ports


def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(
        description="SUPER_PROG - ESP32 Flash Tool v" + SUPER_PROG.VERSION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --port COM3 --flash firmware.bin
  %(prog)s --port /dev/ttyUSB0 --flash app.bin --offset 0x10000
  %(prog)s --list-ports
  %(prog)s --port COM3 --chip-info
        """
    )
    
    parser.add_argument('--version', action='version', 
                       version=f'SUPER_PROG v{SUPER_PROG.VERSION}')
    parser.add_argument('--port', '-p', help='Serial port (e.g., COM3, /dev/ttyUSB0)')
    parser.add_argument('--baud', '-b', type=int, default=115200, 
                       help='Baud rate (default: 115200)')
    parser.add_argument('--flash', '-f', help='Firmware binary file to flash')
    parser.add_argument('--offset', '-o', type=lambda x: int(x, 0), default=0x1000,
                       help='Flash offset in hex (default: 0x1000)')
    parser.add_argument('--erase', '-e', action='store_true', help='Erase entire flash')
    parser.add_argument('--mac', '-m', action='store_true', help='Read MAC address')
    parser.add_argument('--chip-info', action='store_true', help='Read chip information')
    parser.add_argument('--detect', '-d', action='store_true', help='Detect connected device')
    parser.add_argument('--list-ports', action='store_true', help='List all available serial ports')
    
    args = parser.parse_args()
    
    # List ports
    if args.list_ports:
        print("📋 Available Serial Ports:")
        ports = list_ports()
        if ports:
            for port, desc, hwid in ports:
                print(f"  {port}: {desc}")
        else:
            print("  No serial ports found!")
        return
    
    # Port is required for other operations
    if not args.port:
        if not (args.list_ports or args.version):
            parser.error("--port is required. Use --list-ports to find available ports.")
        return
    
    # Initialize tool
    prog = SUPER_PROG(args.port, args.baud)
    
    print(f"\n🚀 SUPER_PROG - ESP32 Flash Tool v{SUPER_PROG.VERSION}\n")
    
    # Detect device
    if args.detect:
        prog.detect_device()
        return
    
    # Read MAC
    if args.mac:
        prog.read_mac()
        return
    
    # Read chip info
    if args.chip_info:
        prog.get_chip_info()
        return
    
    # Erase flash
    if args.erase:
        prog.erase_flash()
        return
    
    # Flash firmware
    if args.flash:
        prog.flash_binary(args.flash, args.offset)
        return
    
    # No action specified
    parser.print_help()


if __name__ == "__main__":
    main()
