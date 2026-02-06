"""
Analytics Engine for Support Platform
Generates comprehensive insights and metrics
"""
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import statistics
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TimeRange(Enum):
    """Time range options for analytics"""
    LAST_24_HOURS = "24h"
    LAST_7_DAYS = "7d"
    LAST_30_DAYS = "30d"
    LAST_90_DAYS = "90d"
    CUSTOM = "custom"


class MetricType(Enum):
    """Available metric types"""
    TICKET_VOLUME = "ticket_volume"
    RESPONSE_TIME = "response_time"
    RESOLUTION_TIME = "resolution_time"
    AGENT_PERFORMANCE = "agent_performance"
    CUSTOMER_SATISFACTION = "customer_satisfaction"
    CATEGORY_DISTRIBUTION = "category_distribution"
    SLA_COMPLIANCE = "sla_compliance"


class AnalyticsEngine:
    """
    Comprehensive analytics engine for support platform.
    Generates insights on tickets, agents, customers, and trends.
    """
    
    def __init__(self):
        # Cache for analytics data
        self.cache: Dict[str, Any] = {}
        self.cache_ttl = timedelta(minutes=5)
        self.last_cache_update = datetime.min
    
    def get_dashboard_metrics(
        self,
        time_range: TimeRange = TimeRange.LAST_30_DAYS,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get comprehensive dashboard metrics
        
        Args:
            time_range: Predefined time range
            start_date: Custom start date (for CUSTOM range)
            end_date: Custom end date (for CUSTOM range)
            
        Returns:
            Dictionary with all dashboard metrics
        """
        dates = self._get_date_range(time_range, start_date, end_date)
        
        # In production, fetch from database
        # For now, return structure with sample data
        
        return {
            'summary': self._get_summary_metrics(dates),
            'ticket_trends': self._get_ticket_trends(dates),
            'agent_performance': self._get_agent_performance_metrics(dates),
            'customer_satisfaction': self._get_satisfaction_trends(dates),
            'sla_compliance': self._get_sla_metrics(dates),
            'category_breakdown': self._get_category_distribution(dates),
            'peak_hours': self._get_peak_hours_analysis(dates),
            'resolution_funnel': self._get_resolution_funnel(dates),
            'time_range': {
                'start': dates[0].isoformat(),
                'end': dates[1].isoformat(),
                'range': time_range.value
            }
        }
    
    def _get_summary_metrics(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get high-level summary metrics"""
        # In production, query database for actual data
        return {
            'total_tickets': 1247,
            'total_tickets_change': 15.3,  # % change from previous period
            'open_tickets': 89,
            'open_tickets_change': -8.2,
            'resolved_tickets': 1158,
            'resolved_tickets_change': 12.1,
            'average_response_time': 12.5,  # minutes
            'response_time_change': -18.7,
            'average_resolution_time': 4.2,  # hours
            'resolution_time_change': -12.3,
            'customer_satisfaction': 4.6,  # out of 5
            'satisfaction_change': 5.4,
            'sla_compliance_rate': 94.3,  # percentage
            'sla_compliance_change': 3.2
        }
    
    def _get_ticket_trends(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get ticket volume trends over time"""
        # Generate daily data points
        start, end = dates
        days = (end - start).days
        
        # Sample trend data
        daily_data = []
        for i in range(days):
            date = start + timedelta(days=i)
            daily_data.append({
                'date': date.isoformat(),
                'created': 35 + (i % 10) * 2,
                'resolved': 32 + (i % 8) * 2,
                'open': 89 + (i % 5) * 3
            })
        
        return {
            'daily_trends': daily_data,
            'weekly_comparison': {
                'current_week': 245,
                'previous_week': 213,
                'change_percentage': 15.0
            },
            'busiest_day': 'Monday',
            'slowest_day': 'Saturday'
        }
    
    def _get_agent_performance_metrics(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get agent performance statistics"""
        # Sample agent data
        agents = [
            {
                'agent_id': 'agent_001',
                'name': 'Alice Johnson',
                'tickets_handled': 156,
                'avg_response_time': 8.3,
                'avg_resolution_time': 3.2,
                'customer_rating': 4.8,
                'sla_compliance': 97.4,
                'active_tickets': 5,
                'status': 'online'
            },
            {
                'agent_id': 'agent_002',
                'name': 'Bob Smith',
                'tickets_handled': 142,
                'avg_response_time': 11.2,
                'avg_resolution_time': 4.1,
                'customer_rating': 4.5,
                'sla_compliance': 93.8,
                'active_tickets': 7,
                'status': 'away'
            },
            {
                'agent_id': 'agent_003',
                'name': 'Carol White',
                'tickets_handled': 178,
                'avg_response_time': 9.7,
                'avg_resolution_time': 3.8,
                'customer_rating': 4.7,
                'sla_compliance': 95.2,
                'active_tickets': 6,
                'status': 'online'
            }
        ]
        
        return {
            'agents': agents,
            'top_performers': sorted(agents, key=lambda x: x['customer_rating'], reverse=True)[:3],
            'total_agents': len(agents),
            'online_agents': len([a for a in agents if a['status'] == 'online']),
            'team_avg_response_time': 9.7,
            'team_avg_resolution_time': 3.7,
            'team_avg_rating': 4.67
        }
    
    def _get_satisfaction_trends(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get customer satisfaction trends"""
        start, end = dates
        days = (end - start).days
        
        # Generate CSAT trend
        csat_trend = []
        for i in range(days):
            date = start + timedelta(days=i)
            csat_trend.append({
                'date': date.isoformat(),
                'csat_score': 4.5 + (i % 7) * 0.1,
                'response_count': 15 + (i % 5) * 2
            })
        
        return {
            'csat_trend': csat_trend,
            'current_csat': 4.6,
            'previous_csat': 4.4,
            'csat_distribution': {
                '5_stars': 65,
                '4_stars': 25,
                '3_stars': 7,
                '2_stars': 2,
                '1_star': 1
            },
            'nps_score': 48,
            'nps_breakdown': {
                'promoters': 58,
                'passives': 32,
                'detractors': 10
            },
            'sentiment_analysis': {
                'positive': 72,
                'neutral': 21,
                'negative': 7
            }
        }
    
    def _get_sla_metrics(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get SLA compliance metrics"""
        return {
            'overall_compliance': 94.3,
            'first_response_compliance': 96.2,
            'resolution_compliance': 92.4,
            'by_priority': {
                'critical': {'compliance': 98.5, 'avg_response': 8.2, 'sla_target': 15},
                'high': {'compliance': 95.7, 'avg_response': 45.3, 'sla_target': 60},
                'medium': {'compliance': 93.2, 'avg_response': 185.5, 'sla_target': 240},
                'low': {'compliance': 90.1, 'avg_response': 420.7, 'sla_target': 480}
            },
            'breaches_this_period': 71,
            'near_breach_warnings': 23,
            'at_risk_tickets': 15
        }
    
    def _get_category_distribution(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get ticket category distribution"""
        categories = {
            'billing': {
                'count': 324,
                'percentage': 26.0,
                'avg_resolution_time': 3.2,
                'satisfaction': 4.5
            },
            'technical': {
                'count': 412,
                'percentage': 33.0,
                'avg_resolution_time': 5.1,
                'satisfaction': 4.3
            },
            'account_access': {
                'count': 198,
                'percentage': 15.9,
                'avg_resolution_time': 2.1,
                'satisfaction': 4.7
            },
            'feature_request': {
                'count': 156,
                'percentage': 12.5,
                'avg_resolution_time': 8.3,
                'satisfaction': 4.2
            },
            'general_inquiry': {
                'count': 157,
                'percentage': 12.6,
                'avg_resolution_time': 1.8,
                'satisfaction': 4.6
            }
        }
        
        return {
            'categories': categories,
            'top_category': 'technical',
            'fastest_resolution': 'general_inquiry',
            'highest_satisfaction': 'account_access'
        }
    
    def _get_peak_hours_analysis(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Analyze peak hours and days"""
        hourly_distribution = {
            str(hour): 20 + (hour - 9) * 5 if 9 <= hour <= 17 else 5
            for hour in range(24)
        }
        
        daily_distribution = {
            'Monday': 245,
            'Tuesday': 238,
            'Wednesday': 251,
            'Thursday': 242,
            'Friday': 198,
            'Saturday': 89,
            'Sunday': 67
        }
        
        return {
            'hourly_distribution': hourly_distribution,
            'daily_distribution': daily_distribution,
            'peak_hour': '14:00-15:00',
            'peak_day': 'Wednesday',
            'quietest_hour': '03:00-04:00',
            'quietest_day': 'Sunday',
            'recommendation': 'Schedule more agents between 2 PM - 5 PM on weekdays'
        }
    
    def _get_resolution_funnel(self, dates: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get ticket resolution funnel analysis"""
        return {
            'stages': [
                {
                    'stage': 'created',
                    'count': 1247,
                    'percentage': 100,
                    'avg_time_to_next': 12.5  # minutes
                },
                {
                    'stage': 'first_response',
                    'count': 1235,
                    'percentage': 99.0,
                    'avg_time_to_next': 3.2  # hours
                },
                {
                    'stage': 'in_progress',
                    'count': 1198,
                    'percentage': 96.1,
                    'avg_time_to_next': 2.8  # hours
                },
                {
                    'stage': 'waiting_customer',
                    'count': 856,
                    'percentage': 68.6,
                    'avg_time_to_next': 8.5  # hours
                },
                {
                    'stage': 'resolved',
                    'count': 1158,
                    'percentage': 92.9,
                    'avg_time_to_next': 0
                }
            ],
            'drop_off_analysis': {
                'unresponded': 12,
                'abandoned': 37,
                'escalated': 52
            },
            'bottlenecks': [
                {
                    'stage': 'waiting_customer',
                    'avg_wait_time': 8.5,
                    'recommendation': 'Send automated reminders after 4 hours'
                }
            ]
        }
    
    def get_agent_leaderboard(
        self,
        metric: str = 'customer_rating',
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get agent leaderboard by specific metric
        
        Args:
            metric: Metric to rank by (customer_rating, tickets_handled, etc.)
            limit: Number of agents to return
            
        Returns:
            List of top agents
        """
        # In production, query database
        agents = [
            {'name': 'Alice Johnson', 'customer_rating': 4.8, 'tickets_handled': 156},
            {'name': 'Carol White', 'customer_rating': 4.7, 'tickets_handled': 178},
            {'name': 'Bob Smith', 'customer_rating': 4.5, 'tickets_handled': 142}
        ]
        
        return sorted(agents, key=lambda x: x.get(metric, 0), reverse=True)[:limit]
    
    def get_category_insights(self, category: str) -> Dict[str, Any]:
        """Get detailed insights for a specific category"""
        return {
            'category': category,
            'total_tickets': 412,
            'trend': 'increasing',
            'common_issues': [
                'API rate limiting',
                'Integration errors',
                'Performance issues'
            ],
            'avg_resolution_time': 5.1,
            'avg_customer_satisfaction': 4.3,
            'top_agents': ['Carol White', 'Alice Johnson'],
            'knowledge_base_suggestions': [
                'API Usage Best Practices',
                'Integration Troubleshooting Guide'
            ]
        }
    
    def generate_executive_report(
        self,
        time_range: TimeRange = TimeRange.LAST_30_DAYS
    ) -> Dict[str, Any]:
        """Generate executive summary report"""
        dates = self._get_date_range(time_range)
        
        return {
            'period': time_range.value,
            'key_metrics': {
                'total_tickets': 1247,
                'resolution_rate': 92.9,
                'customer_satisfaction': 4.6,
                'sla_compliance': 94.3,
                'agent_utilization': 87.5
            },
            'highlights': [
                'Customer satisfaction improved by 5.4%',
                'Response time reduced by 18.7%',
                'SLA compliance up 3.2 points'
            ],
            'concerns': [
                '71 SLA breaches in technical category',
                '15 tickets at risk of breach'
            ],
            'recommendations': [
                'Hire 2 additional agents for technical support',
                'Implement automated responses for common billing questions',
                'Update knowledge base with top 10 issues'
            ],
            'cost_analysis': {
                'ai_api_costs': 234.50,
                'cost_per_ticket': 0.19,
                'savings_vs_manual': 45.2  # percentage
            }
        }
    
    def _get_date_range(
        self,
        time_range: TimeRange,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[datetime, datetime]:
        """Calculate date range from time range enum"""
        end = end_date or datetime.now()
        
        if time_range == TimeRange.LAST_24_HOURS:
            start = end - timedelta(days=1)
        elif time_range == TimeRange.LAST_7_DAYS:
            start = end - timedelta(days=7)
        elif time_range == TimeRange.LAST_30_DAYS:
            start = end - timedelta(days=30)
        elif time_range == TimeRange.LAST_90_DAYS:
            start = end - timedelta(days=90)
        elif time_range == TimeRange.CUSTOM:
            start = start_date or (end - timedelta(days=30))
        else:
            start = end - timedelta(days=30)
        
        return (start, end)


# Example usage
if __name__ == "__main__":
    import json
    
    engine = AnalyticsEngine()
    
    # Get dashboard metrics
    print("=== Dashboard Metrics ===")
    dashboard = engine.get_dashboard_metrics(TimeRange.LAST_30_DAYS)
    
    print("\nSummary:")
    print(json.dumps(dashboard['summary'], indent=2))
    
    print("\nAgent Performance:")
    for agent in dashboard['agent_performance']['agents']:
        print(f"- {agent['name']}: {agent['tickets_handled']} tickets, {agent['customer_rating']}/5 rating")
    
    print("\nSLA Compliance:")
    print(json.dumps(dashboard['sla_compliance'], indent=2))
    
    print("\n=== Executive Report ===")
    report = engine.generate_executive_report()
    print(json.dumps(report, indent=2))
