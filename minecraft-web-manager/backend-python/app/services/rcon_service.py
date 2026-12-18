"""Servicio para gestión de comandos RCON en el servidor Minecraft"""
import asyncio
import re
from typing import Dict
from mcrcon import MCRcon
from pathlib import Path
from app.core.config import settings


class RCONService:
    """Servicio para ejecutar comandos RCON en el servidor Minecraft"""
    
    def __init__(self):
        self.host = settings.RCON_HOST
        self.port = settings.RCON_PORT
        self.password = settings.RCON_PASSWORD or self._get_rcon_password()

    def _read_property(self, key: str) -> str:
        props_file = Path(settings.SERVER_PATH) / "server.properties"
        if not props_file.exists():
            return ""
        try:
            for line in props_file.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith(f"{key}="):
                    return line.split("=", 1)[1].strip()
        except OSError:
            return ""
        return ""

    def refresh_connection_settings(self) -> None:
        self.host = settings.RCON_HOST
        try:
            self.port = int(self._read_property("rcon.port") or settings.RCON_PORT)
        except (TypeError, ValueError):
            self.port = settings.RCON_PORT
        self.password = settings.RCON_PASSWORD or self._read_property("rcon.password") or "admin123"
    
    def _get_rcon_password(self) -> str:
        """Obtener la contraseña RCON desde server.properties"""
        return self._read_property("rcon.password") or "admin123"
    
    async def execute_command(self, command: str) -> str:
        """
        Ejecutar un comando RCON
        
        Args:
            command: Comando a ejecutar (ej: "list", "op player", etc.)
            
        Returns:
            Respuesta del servidor
        """
        self.refresh_connection_settings()
        try:
            return await asyncio.to_thread(self._execute_command, command)
        except Exception as e:
            raise Exception(f"Error ejecutando comando RCON: {str(e)}")

    def _execute_command(self, command: str) -> str:
        with MCRcon(self.host, self.password, port=self.port) as mcr:
            return mcr.command(command)
    
    async def list_players(self) -> Dict[str, any]:
        """
        Listar jugadores conectados
        
        Returns:
            Dict con 'online' (int) y 'players' (list)
        """
        try:
            response = await self.execute_command("list")
            return self.parse_list_response(response)
        except Exception as e:
            return {"online": 0, "max": 0, "players": [], "error": str(e)}

    @staticmethod
    def parse_list_response(response: str) -> Dict[str, object]:
        match = re.search(
            r"There are (\d+) of a max of (\d+) players online(?:\:\s*(.*))?",
            response,
            re.IGNORECASE,
        )
        if not match:
            match = re.search(
                r"There are (\d+) of (\d+) players online(?:\:\s*(.*))?",
                response,
                re.IGNORECASE,
            )
        if not match:
            return {"online": 0, "max": 0, "players": [], "error": "Formato de respuesta RCON no reconocido"}

        online = int(match.group(1))
        max_players = int(match.group(2))
        names = match.group(3) if match.lastindex >= 3 else ""
        players = [name.strip() for name in names.split(",") if name.strip()] if names else []
        return {"online": online, "max": max_players, "players": players}
    
    async def kick_player(self, username: str, reason: str = "") -> bool:
        """
        Expulsar un jugador del servidor
        
        Args:
            username: Nombre del jugador
            reason: Razón del kick (opcional)
            
        Returns:
            True si fue exitoso
        """
        try:
            cmd = f"kick {username}"
            if reason:
                cmd += f" {reason}"
            response = await self.execute_command(cmd)
            return "Kicked" in response or "fue expulsado" in response.lower()
        except Exception:
            return False
    
    async def op_player(self, username: str) -> bool:
        """Otorgar OP a un jugador"""
        try:
            response = await self.execute_command(f"op {username}")
            return "Made" in response or "operator" in response.lower()
        except Exception:
            return False
    
    async def deop_player(self, username: str) -> bool:
        """Remover OP de un jugador"""
        try:
            response = await self.execute_command(f"deop {username}")
            return "operator" in response.lower()
        except Exception:
            return False
    
    async def whitelist_add(self, username: str) -> bool:
        """Agregar jugador a la whitelist"""
        try:
            response = await self.execute_command(f"whitelist add {username}")
            return "Added" in response or "agregado" in response.lower()
        except Exception:
            return False
    
    async def whitelist_remove(self, username: str) -> bool:
        """Remover jugador de la whitelist"""
        try:
            response = await self.execute_command(f"whitelist remove {username}")
            return "Removed" in response or "eliminado" in response.lower()
        except Exception:
            return False
    
    async def whitelist_on(self) -> bool:
        """Activar la whitelist"""
        try:
            response = await self.execute_command("whitelist on")
            return "Turned on" in response or "activada" in response.lower()
        except Exception:
            return False
    
    async def whitelist_off(self) -> bool:
        """Desactivar la whitelist"""
        try:
            response = await self.execute_command("whitelist off")
            return "Turned off" in response or "desactivada" in response.lower()
        except Exception:
            return False
    
    async def whitelist_reload(self) -> bool:
        """Recargar la whitelist desde el archivo"""
        try:
            await self.execute_command("whitelist reload")
            return True
        except Exception:
            return False
    
    async def ban_player(self, username: str, reason: str = "") -> bool:
        """
        Banear un jugador
        
        Args:
            username: Nombre del jugador
            reason: Razón del ban (opcional)
            
        Returns:
            True si fue exitoso
        """
        try:
            cmd = f"ban {username}"
            if reason:
                cmd += f" {reason}"
            response = await self.execute_command(cmd)
            return "Banned" in response or "baneado" in response.lower()
        except Exception:
            return False
    
    async def pardon_player(self, username: str) -> bool:
        """Perdonar/desbanear un jugador"""
        try:
            response = await self.execute_command(f"pardon {username}")
            return "Unbanned" in response or "perdon" in response.lower()
        except Exception:
            return False
    
    async def ban_ip(self, ip: str, reason: str = "") -> bool:
        """
        Banear una dirección IP
        
        Args:
            ip: Dirección IP
            reason: Razón del ban (opcional)
            
        Returns:
            True si fue exitoso
        """
        try:
            cmd = f"ban-ip {ip}"
            if reason:
                cmd += f" {reason}"
            response = await self.execute_command(cmd)
            return "Banned" in response or "baneado" in response.lower()
        except Exception:
            return False
    
    async def pardon_ip(self, ip: str) -> bool:
        """Perdonar/desbanear una IP"""
        try:
            response = await self.execute_command(f"pardon-ip {ip}")
            return "Unbanned" in response or "perdon" in response.lower()
        except Exception:
            return False


# Instancia singleton
rcon_service = RCONService()
