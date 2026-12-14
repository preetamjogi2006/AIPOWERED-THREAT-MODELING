"""
SecuraEmbed Network Monitoring Gateway
=======================================
Standalone Python script that:
- Authenticates with the SecuraEmbed backend using an API key
- Sends periodic heartbeats
- Monitors authorized CCTV network metadata
- Sends collected events to the backend

IMPORTANT: Deploy this gateway only on a system with authorized access
to the CCTV network traffic (mirror port, network TAP, or firewall telemetry).
This script must NOT be used for unauthorized network monitoring.

Usage:
  pip install -r requirements-gateway.txt
  python gateway.py --server http://localhost:8000 --key YOUR_API_KEY
"""

import asyncio
import aiohttp
import argparse
import json
import logging
import sys
import time
import random
from datetime import datetime, timedelta
from collections import defaultdict
from typing import List, Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [GATEWAY] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

GATEWAY_VERSION = "1.0.0"


class EventBuffer:
    """Buffer events when backend is unavailable."""

    def __init__(self, max_size: int = 1000):
        self.events: List[dict] = []
        self.max_size = max_size

    def add(self, event: dict):
        if len(self.events) >= self.max_size:
            self.events.pop(0)  # Drop oldest
        self.events.append(event)

    def flush(self) -> List[dict]:
        events = self.events.copy()
        self.events.clear()
        return events

    def size(self) -> int:
        return len(self.events)


class NetworkMonitoringGateway:
    def __init__(self, server_url: str, api_key: str, heartbeat_interval: int = 30):
        self.server_url = server_url.rstrip("/")
        self.api_key = api_key
        self.heartbeat_interval = heartbeat_interval
        self.buffer = EventBuffer()
        self.running = False
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {"X-Gateway-Key": self.api_key, "Content-Type": "application/json"}

        # Simple in-memory tracking for authorized CCTV IPs
        self.monitored_ips = set()
        self.connection_counts = defaultdict(int)
        self.failed_logins = defaultdict(list)

    async def start(self):
        """Main gateway loop."""
        self.running = True
        logger.info(f"SecuraEmbed Network Monitoring Gateway v{GATEWAY_VERSION} starting...")
        logger.info(f"Backend server: {self.server_url}")
        logger.info("NOTICE: This gateway monitors only authorized CCTV network metadata.")

        connector = aiohttp.TCPConnector(limit=10)
        self.session = aiohttp.ClientSession(connector=connector)

        try:
            await asyncio.gather(
                self._heartbeat_loop(),
                self._event_flush_loop(),
                self._monitoring_loop(),
            )
        finally:
            await self.session.close()

    async def _heartbeat_loop(self):
        """Send periodic heartbeats to backend."""
        while self.running:
            try:
                async with self.session.post(
                    f"{self.server_url}/api/gateways/heartbeat",
                    headers={**self.headers, "version": GATEWAY_VERSION},
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        logger.debug("Heartbeat sent successfully")
                    else:
                        logger.warning(f"Heartbeat failed: HTTP {resp.status}")
            except Exception as e:
                logger.warning(f"Heartbeat error (backend unreachable?): {e}")
            await asyncio.sleep(self.heartbeat_interval)

    async def _event_flush_loop(self):
        """Flush buffered events to backend every 5 seconds."""
        while self.running:
            await asyncio.sleep(5)
            if self.buffer.size() > 0:
                events = self.buffer.flush()
                await self._send_events(events)

    async def _send_events(self, events: List[dict]):
        """Send a batch of events to the backend."""
        if not events:
            return
        try:
            payload = {"events": events}
            async with self.session.post(
                f"{self.server_url}/api/gateways/events",
                headers=self.headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    logger.info(
                        f"Sent {len(events)} events | "
                        f"Incidents created: {data.get('incidents_created', 0)} "
                        f"{data.get('incident_refs', [])}"
                    )
                else:
                    logger.warning(f"Event send failed HTTP {resp.status} — buffering")
                    for ev in events:
                        self.buffer.add(ev)
        except Exception as e:
            logger.warning(f"Event send error: {e} — buffering {len(events)} events")
            for ev in events:
                self.buffer.add(ev)

    async def _monitoring_loop(self):
        """
        Monitoring loop placeholder.
        In a real deployment, this would read from:
        - A mirrored network interface (using scapy/pyshark on authorized mirror port)
        - A network TAP feed
        - Firewall/syslog telemetry API

        This demo version shows the structure and simulates representative events
        to demonstrate the full pipeline.
        """
        logger.info("Monitoring loop started. In production: connect your authorized data source here.")
        logger.info("Demo mode: Press Ctrl+C to stop, or use the /api/incidents/simulate endpoint.")

        while self.running:
            # In real deployment: await self._read_from_tap_or_mirror()
            # Demo: just keep running, events come from simulation endpoint or manual injection
            await asyncio.sleep(10)

    def collect_event(
        self,
        event_type: str,
        source_ip: str,
        destination_ip: str = None,
        device_ip: str = None,
        protocol: str = None,
        port: int = None,
        raw_data: dict = None,
        is_simulated: bool = False,
    ):
        """Add a collected network event to the buffer."""
        event = {
            "event_type": event_type,
            "source_ip": source_ip,
            "destination_ip": destination_ip,
            "device_ip": device_ip,
            "protocol": protocol,
            "port": port,
            "raw_data": raw_data or {},
            "event_time": datetime.utcnow().isoformat(),
            "is_simulated": is_simulated,
        }
        self.buffer.add(event)
        logger.info(f"Event buffered: {event_type} from {source_ip} → {destination_ip or device_ip}")

    def stop(self):
        self.running = False


def parse_args():
    parser = argparse.ArgumentParser(description="SecuraEmbed Network Monitoring Gateway")
    parser.add_argument("--server", default="http://localhost:8000", help="Backend URL")
    parser.add_argument("--key", required=True, help="Gateway API key")
    parser.add_argument("--heartbeat", type=int, default=30, help="Heartbeat interval seconds")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    gateway = NetworkMonitoringGateway(
        server_url=args.server,
        api_key=args.key,
        heartbeat_interval=args.heartbeat,
    )
    try:
        asyncio.run(gateway.start())
    except KeyboardInterrupt:
        gateway.stop()
        logger.info("Gateway stopped.")
