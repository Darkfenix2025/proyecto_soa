# backend/modules/base_agent.py
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import asyncio
from datetime import datetime

class BaseAgent(ABC):
    """Base class for all legal analysis agents."""
    
    def __init__(self, proveedor_ia: str, nombre_agente: str):
        self.proveedor_ia = proveedor_ia
        self.nombre_agente = nombre_agente
        self.timestamp_inicio = None
        self.timestamp_fin = None
    
    @abstractmethod
    async def procesar(self, contexto: Dict[str, Any]) -> Dict[str, Any]:
        """
        Procesa el contexto y devuelve el análisis estructurado.
        
        Args:
            contexto: Diccionario con el contenido a analizar
            
        Returns:
            Diccionario con el análisis estructurado
        """
        pass
    
    def iniciar_procesamiento(self):
        """Marca el inicio del procesamiento."""
        self.timestamp_inicio = datetime.now()
        print(f"INFO: [{self.nombre_agente}] Iniciando procesamiento...")
    
    def finalizar_procesamiento(self):
        """Marca el fin del procesamiento."""
        self.timestamp_fin = datetime.now()
        duracion = (self.timestamp_fin - self.timestamp_inicio).total_seconds()
        print(f"INFO: [{self.nombre_agente}] Procesamiento completado en {duracion:.2f}s")
    
    def obtener_estadisticas(self) -> Dict[str, Any]:
        """Devuelve estadísticas del procesamiento."""
        if not self.timestamp_inicio:
            return {"estado": "no_iniciado"}
        
        stats = {
            "agente": self.nombre_agente,
            "inicio": self.timestamp_inicio.isoformat(),
            "estado": "completado" if self.timestamp_fin else "en_proceso"
        }
        
        if self.timestamp_fin:
            stats["fin"] = self.timestamp_fin.isoformat()
            stats["duracion_segundos"] = (self.timestamp_fin - self.timestamp_inicio).total_seconds()
        
        return stats

class BaseEnjambre(ABC):
    """Base class for agent swarms (enjambres)."""
    
    def __init__(self, proveedor_ia: str, nombre_enjambre: str):
        self.proveedor_ia = proveedor_ia
        self.nombre_enjambre = nombre_enjambre
        self.agentes = []
        self.resultados = {}
    
    @abstractmethod
    async def procesar_etapa(self, contenido_etapa: str, metadatos: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Procesa una etapa procesal específica.
        
        Args:
            contenido_etapa: Texto de la etapa procesal
            metadatos: Información adicional sobre la etapa
            
        Returns:
            Diccionario con el análisis completo de la etapa
        """
        pass
    
    def agregar_agente(self, agente: BaseAgent):
        """Agrega un agente al enjambre."""
        self.agentes.append(agente)
    
    def obtener_estadisticas_enjambre(self) -> Dict[str, Any]:
        """Devuelve estadísticas de todo el enjambre."""
        return {
            "enjambre": self.nombre_enjambre,
            "total_agentes": len(self.agentes),
            "agentes_stats": [agente.obtener_estadisticas() for agente in self.agentes],
            "resultados_disponibles": list(self.resultados.keys())
        }