"""
Real-time Collaboration Features via WebSocket
Handles agent presence, typing indicators, and live ticket updates
"""
from typing import Dict, Set, Optional, Any
from datetime import datetime
from enum import Enum
import json
import asyncio
import logging

logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    """Agent online status"""
    ONLINE = "online"
    AWAY = "away"
    BUSY = "busy"
    OFFLINE = "offline"


class EventType(Enum):
    """WebSocket event types"""
    AGENT_JOINED = "agent_joined"
    AGENT_LEFT = "agent_left"
    STATUS_CHANGED = "status_changed"
    TYPING_START = "typing_start"
    TYPING_STOP = "typing_stop"
    TICKET_UPDATED = "ticket_updated"
    TICKET_ASSIGNED = "ticket_assigned"
    MESSAGE_SENT = "message_sent"
    AGENT_VIEWING = "agent_viewing"
    AGENT_STOPPED_VIEWING = "agent_stopped_viewing"


class CollaborationManager:
    """
    Manages real-time collaboration features for agents.
    Tracks who's viewing what, typing indicators, and broadcasts updates.
    """
    
    def __init__(self):
        # Connected WebSocket connections: user_id -> connection
        self.connections: Dict[str, Any] = {}
        
        # Agent presence: agent_id -> {status, last_seen, current_ticket}
        self.agent_presence: Dict[str, Dict[str, Any]] = {}
        
        # Ticket viewers: ticket_id -> set of agent_ids viewing
        self.ticket_viewers: Dict[str, Set[str]] = {}
        
        # Typing indicators: ticket_id -> set of agent_ids typing
        self.typing_indicators: Dict[str, Set[str]] = {}
        
        # Agent workload: agent_id -> count of active tickets
        self.agent_workload: Dict[str, int] = {}
    
    async def connect_agent(
        self,
        agent_id: str,
        connection: Any,
        status: AgentStatus = AgentStatus.ONLINE
    ):
        """Register new agent connection"""
        self.connections[agent_id] = connection
        
        self.agent_presence[agent_id] = {
            'agent_id': agent_id,
            'status': status.value,
            'last_seen': datetime.now().isoformat(),
            'current_ticket': None,
            'connected_at': datetime.now().isoformat()
        }
        
        if agent_id not in self.agent_workload:
            self.agent_workload[agent_id] = 0
        
        logger.info(f"Agent {agent_id} connected with status {status.value}")
        
        # Broadcast agent joined event
        await self.broadcast_event(
            EventType.AGENT_JOINED,
            {
                'agent_id': agent_id,
                'status': status.value,
                'timestamp': datetime.now().isoformat()
            },
            exclude=[agent_id]
        )
    
    async def disconnect_agent(self, agent_id: str):
        """Handle agent disconnection"""
        if agent_id in self.connections:
            del self.connections[agent_id]
        
        if agent_id in self.agent_presence:
            self.agent_presence[agent_id]['status'] = AgentStatus.OFFLINE.value
            self.agent_presence[agent_id]['last_seen'] = datetime.now().isoformat()
        
        # Remove from all ticket viewers
        for ticket_id in list(self.ticket_viewers.keys()):
            if agent_id in self.ticket_viewers[ticket_id]:
                self.ticket_viewers[ticket_id].remove(agent_id)
                if not self.ticket_viewers[ticket_id]:
                    del self.ticket_viewers[ticket_id]
        
        # Remove from typing indicators
        for ticket_id in list(self.typing_indicators.keys()):
            if agent_id in self.typing_indicators[ticket_id]:
                self.typing_indicators[ticket_id].remove(agent_id)
                if not self.typing_indicators[ticket_id]:
                    del self.typing_indicators[ticket_id]
        
        logger.info(f"Agent {agent_id} disconnected")
        
        # Broadcast agent left event
        await self.broadcast_event(
            EventType.AGENT_LEFT,
            {
                'agent_id': agent_id,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def update_agent_status(
        self,
        agent_id: str,
        status: AgentStatus
    ):
        """Update agent's status"""
        if agent_id in self.agent_presence:
            old_status = self.agent_presence[agent_id]['status']
            self.agent_presence[agent_id]['status'] = status.value
            self.agent_presence[agent_id]['last_seen'] = datetime.now().isoformat()
            
            logger.info(f"Agent {agent_id} status changed: {old_status} -> {status.value}")
            
            # Broadcast status change
            await self.broadcast_event(
                EventType.STATUS_CHANGED,
                {
                    'agent_id': agent_id,
                    'old_status': old_status,
                    'new_status': status.value,
                    'timestamp': datetime.now().isoformat()
                }
            )
    
    async def agent_viewing_ticket(
        self,
        agent_id: str,
        ticket_id: str
    ):
        """Mark agent as viewing a ticket"""
        if ticket_id not in self.ticket_viewers:
            self.ticket_viewers[ticket_id] = set()
        
        self.ticket_viewers[ticket_id].add(agent_id)
        
        if agent_id in self.agent_presence:
            self.agent_presence[agent_id]['current_ticket'] = ticket_id
            self.agent_presence[agent_id]['last_seen'] = datetime.now().isoformat()
        
        logger.info(f"Agent {agent_id} viewing ticket {ticket_id}")
        
        # Notify other agents viewing the same ticket
        await self.broadcast_to_ticket(
            ticket_id,
            EventType.AGENT_VIEWING,
            {
                'agent_id': agent_id,
                'ticket_id': ticket_id,
                'viewers': list(self.ticket_viewers[ticket_id]),
                'timestamp': datetime.now().isoformat()
            },
            exclude=[agent_id]
        )
    
    async def agent_stopped_viewing(
        self,
        agent_id: str,
        ticket_id: str
    ):
        """Mark agent as no longer viewing a ticket"""
        if ticket_id in self.ticket_viewers:
            self.ticket_viewers[ticket_id].discard(agent_id)
            if not self.ticket_viewers[ticket_id]:
                del self.ticket_viewers[ticket_id]
        
        if agent_id in self.agent_presence:
            self.agent_presence[agent_id]['current_ticket'] = None
        
        logger.info(f"Agent {agent_id} stopped viewing ticket {ticket_id}")
        
        # Notify other agents
        await self.broadcast_to_ticket(
            ticket_id,
            EventType.AGENT_STOPPED_VIEWING,
            {
                'agent_id': agent_id,
                'ticket_id': ticket_id,
                'viewers': list(self.ticket_viewers.get(ticket_id, [])),
                'timestamp': datetime.now().isoformat()
            },
            exclude=[agent_id]
        )
    
    async def agent_typing(
        self,
        agent_id: str,
        ticket_id: str,
        is_typing: bool
    ):
        """Update typing indicator for agent"""
        if ticket_id not in self.typing_indicators:
            self.typing_indicators[ticket_id] = set()
        
        if is_typing:
            self.typing_indicators[ticket_id].add(agent_id)
            event_type = EventType.TYPING_START
        else:
            self.typing_indicators[ticket_id].discard(agent_id)
            if not self.typing_indicators[ticket_id]:
                del self.typing_indicators[ticket_id]
            event_type = EventType.TYPING_STOP
        
        # Notify other agents viewing the ticket
        await self.broadcast_to_ticket(
            ticket_id,
            event_type,
            {
                'agent_id': agent_id,
                'ticket_id': ticket_id,
                'typing_agents': list(self.typing_indicators.get(ticket_id, [])),
                'timestamp': datetime.now().isoformat()
            },
            exclude=[agent_id]
        )
    
    async def broadcast_ticket_update(
        self,
        ticket_id: str,
        update_type: str,
        data: Dict[str, Any]
    ):
        """Broadcast ticket update to all viewers"""
        await self.broadcast_to_ticket(
            ticket_id,
            EventType.TICKET_UPDATED,
            {
                'ticket_id': ticket_id,
                'update_type': update_type,
                'data': data,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def broadcast_message(
        self,
        ticket_id: str,
        message: Dict[str, Any]
    ):
        """Broadcast new message to ticket viewers"""
        await self.broadcast_to_ticket(
            ticket_id,
            EventType.MESSAGE_SENT,
            {
                'ticket_id': ticket_id,
                'message': message,
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def broadcast_ticket_assignment(
        self,
        ticket_id: str,
        assigned_to: str,
        assigned_by: Optional[str] = None
    ):
        """Broadcast ticket assignment"""
        # Update workload
        if assigned_to in self.agent_workload:
            self.agent_workload[assigned_to] += 1
        else:
            self.agent_workload[assigned_to] = 1
        
        await self.broadcast_event(
            EventType.TICKET_ASSIGNED,
            {
                'ticket_id': ticket_id,
                'assigned_to': assigned_to,
                'assigned_by': assigned_by,
                'workload': self.agent_workload.get(assigned_to, 0),
                'timestamp': datetime.now().isoformat()
            }
        )
    
    async def broadcast_to_ticket(
        self,
        ticket_id: str,
        event_type: EventType,
        data: Dict[str, Any],
        exclude: Optional[list] = None
    ):
        """Broadcast event to all agents viewing a specific ticket"""
        if ticket_id not in self.ticket_viewers:
            return
        
        viewers = self.ticket_viewers[ticket_id]
        exclude = exclude or []
        
        message = {
            'event': event_type.value,
            'data': data
        }
        
        for agent_id in viewers:
            if agent_id not in exclude and agent_id in self.connections:
                try:
                    connection = self.connections[agent_id]
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to agent {agent_id}: {str(e)}")
    
    async def broadcast_event(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        exclude: Optional[list] = None
    ):
        """Broadcast event to all connected agents"""
        exclude = exclude or []
        
        message = {
            'event': event_type.value,
            'data': data
        }
        
        for agent_id, connection in self.connections.items():
            if agent_id not in exclude:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error broadcasting to agent {agent_id}: {str(e)}")
    
    def get_agent_presence(self, agent_id: Optional[str] = None) -> Dict[str, Any]:
        """Get presence information for agent(s)"""
        if agent_id:
            return self.agent_presence.get(agent_id, {})
        return self.agent_presence.copy()
    
    def get_ticket_viewers(self, ticket_id: str) -> list:
        """Get list of agents currently viewing a ticket"""
        return list(self.ticket_viewers.get(ticket_id, []))
    
    def get_typing_agents(self, ticket_id: str) -> list:
        """Get list of agents currently typing in a ticket"""
        return list(self.typing_indicators.get(ticket_id, []))
    
    def get_online_agents(self) -> list:
        """Get list of online agents"""
        return [
            agent_id for agent_id, presence in self.agent_presence.items()
            if presence['status'] == AgentStatus.ONLINE.value
        ]
    
    def get_agent_workload(self, agent_id: str) -> int:
        """Get current workload for an agent"""
        return self.agent_workload.get(agent_id, 0)
    
    def get_all_workloads(self) -> Dict[str, int]:
        """Get workload for all agents"""
        return self.agent_workload.copy()


# Global collaboration manager instance
collaboration_manager = CollaborationManager()


# Example WebSocket endpoint handler (for FastAPI)
"""
from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws/agent/{agent_id}")
async def websocket_endpoint(websocket: WebSocket, agent_id: str):
    await websocket.accept()
    await collaboration_manager.connect_agent(agent_id, websocket)
    
    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get('event')
            
            if event_type == 'viewing_ticket':
                await collaboration_manager.agent_viewing_ticket(
                    agent_id,
                    data['ticket_id']
                )
            elif event_type == 'stopped_viewing':
                await collaboration_manager.agent_stopped_viewing(
                    agent_id,
                    data['ticket_id']
                )
            elif event_type == 'typing':
                await collaboration_manager.agent_typing(
                    agent_id,
                    data['ticket_id'],
                    data['is_typing']
                )
            elif event_type == 'status_change':
                await collaboration_manager.update_agent_status(
                    agent_id,
                    AgentStatus(data['status'])
                )
                
    except WebSocketDisconnect:
        await collaboration_manager.disconnect_agent(agent_id)
"""
