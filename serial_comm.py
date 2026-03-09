
import serial
import time

class SerialConn:
    def __init__(self, port, baud=9600, timeout=2):
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self.ser = None

    def open(self):
        if self.ser and self.ser.is_open:
            return
        self.ser = serial.Serial(self.port, self.baud, timeout=self.timeout)
        # give Arduino time to reset
        time.sleep(2)

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    def readline(self):
        """Return one decoded line (str) or '' if timeout."""
        if not self.ser:
            raise RuntimeError("Serial port not open")
        raw = self.ser.readline()
        if not raw:
            return ""
        try:
            return raw.decode(errors="ignore").strip()
        except:
            return raw.decode('utf-8', 'ignore').strip()

    def send(self, line):
        """Send a command line terminated by newline"""
        if not self.ser:
            raise RuntimeError("Serial port not open")
        self.ser.write((str(line).strip() + "\n").encode())