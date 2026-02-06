"""
SLA (Service Level Agreement) Tracking and Alerting
Monitors ticket response and resolution times with automated alerts
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
from pydantic import BaseModel
import asyncio
import logging

logger = logging.getLogger(__name__)


class Priority(Enum):
    """Ticket priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SLAMetric(Enum):
    """SLA metric types"""
    FIRST_RESPONSE = "first_response"
    RESOLUTION = "resolution"
    ESCALATION = "escalation"


class SLAStatus(Enum):
    """SLA compliance status"""
    COMPLIANT = "compliant"
    WARNING = "warning"  # Approaching breach
    BREACHED = "breached"


class SLAPolicy(BaseModel):
    """SLA policy definition"""
    priority: Priority
    first_response_minutes: int  # Time to first agent response
    resolution_hours: int  # Time to resolve
    warning_threshold: float = 0.8  # Trigger warning at 80% of time


class SLATracker:
    """
    Tracks SLA compliance for tickets and sends alerts for violations.
    Integrates with Prometheus for metrics collection.
    """
    
    # Default SLA policies by priority
    DEFAULT_POLICIES = {
        Priority.CRITICAL: SLAPolicy(
            priority=Priority.CRITICAL,
            first_response_minutes=15,
            resolution_hours=4
        ),
        Priority.HIGH: SLAPolicy(
            priority=Priority.HIGH,
            first_response_minutes=60,
            resolution_hours=24
        ),
        Priority.MEDIUM: SLAPolicy(
            priority=Priority.MEDIUM,
            first_response_minutes=240,  # 4 hours
            resolution_hours=48
        ),
        Priority.LOW: SLAPolicy(
            priority=Priority.LOW,
            first_response_minutes=480,  # 8 hours
            resolution_hours=72
        )
    }
    
    def __init__(self, policies: Optional[Dict[Priority, SLAPolicy]] = None):
        self.policies = policies or self.DEFAULT_POLICIES
        
        # Track active tickets: ticket_id -> ticket data
        self.active_tickets: Dict[str, Dict[str, Any]] = {}
        
        # Alert callbacks
        self.alert_callbacks: List[callable] = []
        
        # Metrics storage
        self.metrics = {
            'total_tickets': 0,
            'sla_compliant': 0,
            'sla_breached': 0,
            'average_response_time': 0.0,
            'average_resolution_time': 0.0
        }
    
    def start_tracking(
        self,
        ticket_id: str,
        priority: str,
        created_at: Optional[datetime] = None
    ):
        """Start tracking SLA for a new ticket"""
        try:
            priority_enum = Priority(priority.lower())
            policy = self.policies.get(priority_enum)
            
            if not policy:
                logger.warning(f"No SLA policy for priority: {priority}")
                return
            
            created = created_at or datetime.now()
            
            self.active_tickets[ticket_id] = {
                'ticket_id': ticket_id,
                'priority': priority_enum,
                'policy': policy,
                'created_at': created,
                'first_response_at': None,
                'resolved_at': None,
                'first_response_sla_status': SLAStatus.COMPLIANT,
                'resolution_sla_status': SLAStatus.COMPLIANT,
                'alerts_sent': []
            }
            
            self.metrics['total_tickets'] += 1
            
            logger.info(f"Started SLA tracking for ticket {ticket_id} with priority {priority}")
            
            # Schedule SLA checks
            asyncio.create_task(self._monitor_ticket_sla(ticket_id))
            
        except ValueError as e:
            logger.error(f"Invalid priority: {priority}")
    
    def record_first_response(
        self,
        ticket_id: str,
        response_at: Optional[datetime] = None
    ):
        """Record first agent response to ticket"""
        if ticket_id not in self.active_tickets:
            logger.warning(f"Ticket {ticket_id} not being tracked")
            return
        
        ticket = self.active_tickets[ticket_id]
        
        if ticket['first_response_at']:
            logger.debug(f"First response already recorded for {ticket_id}")
            return
        
        response_time = response_at or datetime.now()
        ticket['first_response_at'] = response_time
        
        # Calculate response time
        response_minutes = (response_time - ticket['created_at']).total_seconds() / 60
        policy = ticket['policy']
        
        # Check SLA compliance
        if response_minutes <= policy.first_response_minutes:
            ticket['first_response_sla_status'] = SLAStatus.COMPLIANT
            logger.info(f"Ticket {ticket_id} first response within SLA: {response_minutes:.1f} minutes")
        else:
            ticket['first_response_sla_status'] = SLAStatus.BREACHED
            self.metrics['sla_breached'] += 1
            logger.warning(f"Ticket {ticket_id} first response SLA breached: {response_minutes:.1f} > {policy.first_response_minutes} minutes")
            
            # Send alert
            self._send_alert(
                ticket_id,
                SLAMetric.FIRST_RESPONSE,
                SLAStatus.BREACHED,
                {
                    'response_time_minutes': response_minutes,
                    'sla_minutes': policy.first_response_minutes
                }
            )
        
        # Update average response time
        self._update_average_response_time(response_minutes)
    
    def record_resolution(
        self,
        ticket_id: str,
        resolved_at: Optional[datetime] = None
    ):
        """Record ticket resolution"""
        if ticket_id not in self.active_tickets:
            logger.warning(f"Ticket {ticket_id} not being tracked")
            return
        
        ticket = self.active_tickets[ticket_id]
        
        resolution_time = resolved_at or datetime.now()
        ticket['resolved_at'] = resolution_time
        
        # Calculate resolution time
        resolution_hours = (resolution_time - ticket['created_at']).total_seconds() / 3600
        policy = ticket['policy']
        
        # Check SLA compliance
        if resolution_hours <= policy.resolution_hours:
            ticket['resolution_sla_status'] = SLAStatus.COMPLIANT
            self.metrics['sla_compliant'] += 1
            logger.info(f"Ticket {ticket_id} resolved within SLA: {resolution_hours:.1f} hours")
        else:
            ticket['resolution_sla_status'] = SLAStatus.BREACHED
            self.metrics['sla_breached'] += 1
            logger.warning(f"Ticket {ticket_id} resolution SLA breached: {resolution_hours:.1f} > {policy.resolution_hours} hours")
            
            # Send alert
            self._send_alert(
                ticket_id,
                SLAMetric.RESOLUTION,
                SLAStatus.BREACHED,
                {
                    'resolution_time_hours': resolution_hours,
                    'sla_hours': policy.resolution_hours
                }
            )
        
        # Update average resolution time
        self._update_average_resolution_time(resolution_hours)
        
        # Remove from active tracking
        del self.active_tickets[ticket_id]
    
    async def _monitor_ticket_sla(self, ticket_id: str):
        """Monitor ticket SLA and send warnings"""
        while ticket_id in self.active_tickets:
            ticket = self.active_tickets[ticket_id]
            policy = ticket['policy']
            now = datetime.now()
            
            # Check first response SLA
            if not ticket['first_response_at']:
                elapsed_minutes = (now - ticket['created_at']).total_seconds() / 60
                warning_threshold_minutes = policy.first_response_minutes * policy.warning_threshold
                
                if elapsed_minutes >= warning_threshold_minutes:
                    if SLAMetric.FIRST_RESPONSE.value not in ticket['alerts_sent']:
                        ticket['first_response_sla_status'] = SLAStatus.WARNING
                        self._send_alert(
                            ticket_id,
                            SLAMetric.FIRST_RESPONSE,
                            SLAStatus.WARNING,
                            {
                                'elapsed_minutes': elapsed_minutes,
                                'sla_minutes': policy.first_response_minutes,
                                'time_remaining_minutes': policy.first_response_minutes - elapsed_minutes
                            }
                        )
                        ticket['alerts_sent'].append(SLAMetric.FIRST_RESPONSE.value)
            
            # Check resolution SLA
            if not ticket['resolved_at']:
                elapsed_hours = (now - ticket['created_at']).total_seconds() / 3600
                warning_threshold_hours = policy.resolution_hours * policy.warning_threshold
                
                if elapsed_hours >= warning_threshold_hours:
                    if SLAMetric.RESOLUTION.value not in ticket['alerts_sent']:
                        ticket['resolution_sla_status'] = SLAStatus.WARNING
                        self._send_alert(
                            ticket_id,
                            SLAMetric.RESOLUTION,
                            SLAStatus.WARNING,
                            {
                                'elapsed_hours': elapsed_hours,
                                'sla_hours': policy.resolution_hours,
                                'time_remaining_hours': policy.resolution_hours - elapsed_hours
                            }
                        )
                        ticket['alerts_sent'].append(SLAMetric.RESOLUTION.value)
            
            # Check every minute
            await asyncio.sleep(60)
    
    def _send_alert(
        self,
        ticket_id: str,
        metric: SLAMetric,
        status: SLAStatus,
        data: Dict[str, Any]
    ):
        """Send SLA alert"""
        alert = {
            'ticket_id': ticket_id,
            'metric': metric.value,
            'status': status.value,
            'data': data,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.warning(f"SLA Alert: {alert}")
        
        # Call registered callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {str(e)}")
    
    def register_alert_callback(self, callback: callable):
        """Register callback for SLA alerts"""
        self.alert_callbacks.append(callback)
    
    def get_ticket_sla_status(self, ticket_id: str) -> Optional[Dict[str, Any]]:
        """Get current SLA status for a ticket"""
        if ticket_id not in self.active_tickets:
            return None
        
        ticket = self.active_tickets[ticket_id]
        policy = ticket['policy']
        now = datetime.now()
        
        status = {
            'ticket_id': ticket_id,
            'priority': ticket['priority'].value,
            'first_response': {
                'status': ticket['first_response_sla_status'].value,
                'responded_at': ticket['first_response_at'].isoformat() if ticket['first_response_at'] else None,
                'sla_minutes': policy.first_response_minutes
            },
            'resolution': {
                'status': ticket['resolution_sla_status'].value,
                'resolved_at': ticket['resolved_at'].isoformat() if ticket['resolved_at'] else None,
                'sla_hours': policy.resolution_hours
            }
        }
        
        # Calculate time remaining
        if not ticket['first_response_at']:
            elapsed = (now - ticket['created_at']).total_seconds() / 60
            status['first_response']['elapsed_minutes'] = elapsed
            status['first_response']['remaining_minutes'] = max(0, policy.first_response_minutes - elapsed)
        
        if not ticket['resolved_at']:
            elapsed = (now - ticket['created_at']).total_seconds() / 3600
            status['resolution']['elapsed_hours'] = elapsed
            status['resolution']['remaining_hours'] = max(0, policy.resolution_hours - elapsed)
        
        return status
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get SLA metrics"""
        total = self.metrics['total_tickets']
        
        return {
            'total_tickets': total,
            'sla_compliant': self.metrics['sla_compliant'],
            'sla_breached': self.metrics['sla_breached'],
            'compliance_rate': (self.metrics['sla_compliant'] / total * 100) if total > 0 else 0,
            'average_response_time_minutes': self.metrics['average_response_time'],
            'average_resolution_time_hours': self.metrics['average_resolution_time'],
            'active_tickets': len(self.active_tickets)
        }
    
    def _update_average_response_time(self, response_minutes: float):
        """Update rolling average response time"""
        current_avg = self.metrics['average_response_time']
        count = self.metrics['total_tickets']
        self.metrics['average_response_time'] = (current_avg * (count - 1) + response_minutes) / count
    
    def _update_average_resolution_time(self, resolution_hours: float):
        """Update rolling average resolution time"""
        current_avg = self.metrics['average_resolution_time']
        completed = self.metrics['sla_compliant'] + self.metrics['sla_breached']
        if completed > 0:
            self.metrics['average_resolution_time'] = (current_avg * (completed - 1) + resolution_hours) / completed


# Example usage
if __name__ == "__main__":
    import time
    
    # Alert callback
    def on_sla_alert(alert):
        print(f"\n🚨 SLA ALERT:")
        print(f"  Ticket: {alert['ticket_id']}")
        print(f"  Metric: {alert['metric']}")
        print(f"  Status: {alert['status']}")
        print(f"  Data: {alert['data']}")
    
    # Initialize tracker
    tracker = SLATracker()
    tracker.register_alert_callback(on_sla_alert)
    
    # Simulate ticket lifecycle
    print("Creating high priority ticket...")
    tracker.start_tracking("TKT-001", "high")
    
    print("Waiting 30 seconds (simulating time)...")
    time.sleep(2)  # In real scenario this would be actual time passage
    
    print("Recording first response...")
    tracker.record_first_response("TKT-001")
    
    print("\nTicket SLA Status:")
    status = tracker.get_ticket_sla_status("TKT-001")
    print(f"First Response: {status['first_response']}")
    print(f"Resolution: {status['resolution']}")
    
    print("\nRecording resolution...")
    tracker.record_resolution("TKT-001")
    
    print("\nOverall Metrics:")
    metrics = tracker.get_metrics()
    for key, value in metrics.items():
        print(f"  {key}: {value}")
