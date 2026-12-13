"""
IT Management Suite Agent
Lightweight agent for computer monitoring and management
"""
import asyncio
import json
import platform
import socket
import uuid
import psutil
import wmi
import requests
import structlog
from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel

logger = structlog.get_logger()


class AgentConfig(BaseModel):
    server_url: str = "http://localhost:8000"
    agent_id: str = ""
    computer_id: str = ""
    heartbeat_interval: int = 30
    metrics_interval: int = 60


class ITMSAgent:
    def __init__(self, config: AgentConfig):
        self.config = config
        self.session = requests.Session()
        self.running = False
        self.wmi_conn = None

    def initialize(self):
        """Initialize agent"""
        # Generate agent ID if not set
        if not self.config.agent_id:
            self.config.agent_id = str(uuid.uuid4())

        # Initialize WMI
        try:
            self.wmi_conn = wmi.WMI()
        except Exception as e:
            logger.warning("WMI initialization failed", error=str(e))

        logger.info("Agent initialized", agent_id=self.config.agent_id)

    def get_system_info(self) -> Dict[str, Any]:
        """Collect system information"""
        info = {
            "hostname": socket.gethostname(),
            "platform": platform.system(),
            "platform_version": platform.version(),
            "architecture": platform.machine(),
            "cpu_count": psutil.cpu_count(),
            "cpu_freq": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
            "memory_total": psutil.virtual_memory().total,
            "disk_partitions": [],
            "network_interfaces": [],
        }

        # Disk info
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                info["disk_partitions"].append({
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "fstype": partition.fstype,
                    "total": usage.total,
                    "used": usage.used,
                    "free": usage.free,
                })
            except Exception:
                pass

        # Network info
        for interface, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    info["network_interfaces"].append({
                        "name": interface,
                        "ip": addr.address,
                        "netmask": addr.netmask,
                    })

        return info

    def get_hardware_info(self) -> Dict[str, Any]:
        """Collect detailed hardware information via WMI"""
        if not self.wmi_conn:
            return {}

        hw = {}

        try:
            # CPU
            cpu = self.wmi_conn.Win32_Processor()[0]
            hw["cpu_name"] = cpu.Name
            hw["cpu_cores"] = cpu.NumberOfCores
            hw["cpu_threads"] = cpu.NumberOfLogicalProcessors
            hw["cpu_max_clock"] = cpu.MaxClockSpeed / 1000.0
            hw["cpu_architecture"] = cpu.Architecture
        except Exception:
            pass

        try:
            # Motherboard
            mb = self.wmi_conn.Win32_BaseBoard()[0]
            hw["motherboard_manufacturer"] = mb.Manufacturer
            hw["motherboard_model"] = mb.Product
            hw["motherboard_serial"] = mb.SerialNumber
        except Exception:
            pass

        try:
            # BIOS
            bios = self.wmi_conn.Win32_BIOS()[0]
            hw["bios_version"] = bios.SMBIOSBIOSVersion
            hw["bios_vendor"] = bios.Manufacturer
            hw["bios_date"] = bios.ReleaseDate
        except Exception:
            pass

        try:
            # RAM
            ram_modules = self.wmi_conn.Win32_PhysicalMemory()
            hw["ram_slots"] = len(ram_modules)
            if ram_modules:
                hw["ram_type"] = ram_modules[0].MemoryType
                hw["ram_speed"] = ram_modules[0].Speed
        except Exception:
            pass

        try:
            # TPM
            tpm = self.wmi_conn.Win32_Tpm()
            if tpm:
                hw["tpm_version"] = tpm[0].SpecVersion
        except Exception:
            pass

        return hw

    def get_installed_software(self) -> list:
        """Get installed software list"""
        software = []

        if not self.wmi_conn:
            return software

        try:
            for item in self.wmi_conn.Win32_Product():
                software.append({
                    "name": item.Name,
                    "version": item.Version,
                    "publisher": item.Vendor,
                    "install_date": str(item.InstallDate) if item.InstallDate else None,
                    "install_location": item.InstallLocation,
                    "uninstall_string": item.UninstallString,
                })
        except Exception as e:
            logger.warning("Failed to get software list", error=str(e))

        return software

    def get_current_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics"""
        metrics = {}

        # CPU
        metrics["cpu_usage"] = psutil.cpu_percent(interval=1)

        # Memory
        mem = psutil.virtual_memory()
        metrics["ram_usage"] = mem.percent
        metrics["ram_available"] = mem.available
        metrics["ram_total"] = mem.total

        # Disk
        disk = psutil.disk_usage('/')
        metrics["disk_usage"] = (disk.used / disk.total) * 100
        metrics["disk_free"] = disk.free
        metrics["disk_total"] = disk.total

        # Network
        net = psutil.net_io_counters()
        metrics["network_bytes_sent"] = net.bytes_sent
        metrics["network_bytes_recv"] = net.bytes_recv

        # Processes
        metrics["process_count"] = len(psutil.pids())

        # Temperature (if available)
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    for entry in entries:
                        if entry.current:
                            metrics[f"temp_{name}"] = entry.current
                            break
        except Exception:
            pass

        return metrics

    async def send_heartbeat(self):
        """Send heartbeat to server"""
        try:
            data = {
                "agent_id": self.config.agent_id,
                "computer_id": self.config.computer_id,
                "timestamp": datetime.utcnow().isoformat(),
                "status": "online",
            }
            response = self.session.post(
                f"{self.config.server_url}/api/v1/agents/heartbeat",
                json=data,
                timeout=10,
            )
            if response.status_code == 200:
                result = response.json()
                if "computer_id" in result:
                    self.config.computer_id = result["computer_id"]
                return True
        except Exception as e:
            logger.warning("Heartbeat failed", error=str(e))
        return False

    async def send_metrics(self, metrics: Dict[str, Any]):
        """Send metrics to server"""
        try:
            data = {
                "computer_id": self.config.computer_id,
                "metrics": metrics,
                "timestamp": datetime.utcnow().isoformat(),
            }
            response = self.session.post(
                f"{self.config.server_url}/api/v1/monitoring/metrics",
                json=data,
                timeout=10,
            )
            return response.status_code == 200
        except Exception as e:
            logger.warning("Metrics send failed", error=str(e))
        return False

    async def register(self):
        """Register agent with server"""
        try:
            system_info = self.get_system_info()
            hardware_info = self.get_hardware_info()

            data = {
                "agent_id": self.config.agent_id,
                "hostname": system_info["hostname"],
                "ip_address": system_info["network_interfaces"][0]["ip"] if system_info["network_interfaces"] else None,
                "mac_address": self.get_mac_address(),
                "os": self.get_os_type(),
                "os_version": platform.version(),
                "system_info": system_info,
                "hardware_info": hardware_info,
            }

            response = self.session.post(
                f"{self.config.server_url}/api/v1/agents/register",
                json=data,
                timeout=15,
            )

            if response.status_code == 200:
                result = response.json()
                self.config.computer_id = result.get("computer_id", "")
                logger.info("Agent registered", computer_id=self.config.computer_id)
                return True
        except Exception as e:
            logger.error("Registration failed", error=str(e))
        return False

    def get_mac_address(self) -> Optional[str]:
        """Get primary MAC address"""
        try:
            for interface, addrs in psutil.net_if_addrs().items():
                for addr in addrs:
                    if addr.family == psutil.AF_LINK:
                        return addr.address
        except Exception:
            pass
        return None

    def get_os_type(self) -> str:
        """Get OS type for API"""
        system = platform.system().lower()
        if system == "windows":
            version = platform.version()
            if "10.0" in version:
                return "windows_11" if int(platform.release()) >= 22000 else "windows_10"
            return "windows_10"
        elif system == "linux":
            return "linux"
        elif system == "darwin":
            return "macos"
        return "other"

    async def run(self):
        """Main agent loop"""
        self.running = True

        # Register on startup
        await self.register()

        # Initial hardware/software scan
        hardware = self.get_hardware_info()
        software = self.get_installed_software()

        # Send initial data
        await self.send_hardware_info(hardware)
        await self.send_software_info(software)

        # Main loop
        last_metrics = 0
        while self.running:
            now = datetime.utcnow().timestamp()

            # Heartbeat
            await self.send_heartbeat()

            # Metrics
            if now - last_metrics >= self.config.metrics_interval:
                metrics = self.get_current_metrics()
                await self.send_metrics(metrics)
                last_metrics = now

            await asyncio.sleep(self.config.heartbeat_interval)

    async def send_hardware_info(self, hardware: Dict[str, Any]):
        """Send hardware info to server"""
        try:
            data = {
                "computer_id": self.config.computer_id,
                "hardware": hardware,
            }
            self.session.post(
                f"{self.config.server_url}/api/v1/hardware/{self.config.computer_id}",
                json=data,
                timeout=10,
            )
        except Exception as e:
            logger.warning("Hardware info send failed", error=str(e))

    async def send_software_info(self, software: list):
        """Send software info to server"""
        try:
            data = {
                "computer_id": self.config.computer_id,
                "software": software,
            }
            self.session.post(
                f"{self.config.server_url}/api/v1/software/sync",
                json=data,
                timeout=15,
            )
        except Exception as e:
            logger.warning("Software info send failed", error=str(e))

    def stop(self):
        """Stop agent"""
        self.running = False


async def main():
    config = AgentConfig()
    agent = ITMSAgent(config)
    agent.initialize()

    try:
        await agent.run()
    except KeyboardInterrupt:
        logger.info("Agent stopped by user")
    finally:
        agent.stop()


if __name__ == "__main__":
    asyncio.run(main())