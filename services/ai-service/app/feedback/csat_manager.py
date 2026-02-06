"""
Customer Satisfaction (CSAT) and NPS Tracking
Post-resolution surveys and feedback analysis
"""
from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
import statistics
import logging

logger = logging.getLogger(__name__)


class FeedbackType(Enum):
    """Type of feedback survey"""
    CSAT = "csat"  # Customer Satisfaction Score
    NPS = "nps"    # Net Promoter Score
    CES = "ces"    # Customer Effort Score


class NPSCategory(Enum):
    """NPS respondent categories"""
    DETRACTOR = "detractor"   # 0-6
    PASSIVE = "passive"       # 7-8
    PROMOTER = "promoter"     # 9-10


class FeedbackSurvey(BaseModel):
    """Feedback survey model"""
    survey_id: str
    ticket_id: str
    survey_type: FeedbackType
    score: Optional[int] = None
    comment: Optional[str] = None
    category: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    sentiment: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    responded_at: Optional[datetime] = None


class FeedbackManager:
    """
    Manages customer satisfaction surveys and feedback collection.
    Tracks CSAT, NPS, and CES metrics with automated analysis.
    """
    
    def __init__(self):
        # Store feedback: ticket_id -> feedback
        self.feedback_data: Dict[str, FeedbackSurvey] = {}
        
        # Analytics cache
        self.analytics_cache = {
            'last_updated': None,
            'metrics': {}
        }
    
    def create_survey(
        self,
        ticket_id: str,
        survey_type: FeedbackType = FeedbackType.CSAT
    ) -> FeedbackSurvey:
        """
        Create a new feedback survey for a resolved ticket
        
        Args:
            ticket_id: Ticket identifier
            survey_type: Type of survey (CSAT, NPS, CES)
            
        Returns:
            FeedbackSurvey object
        """
        import uuid
        
        survey_id = f"{survey_type.value}_{ticket_id}_{uuid.uuid4().hex[:8]}"
        
        survey = FeedbackSurvey(
            survey_id=survey_id,
            ticket_id=ticket_id,
            survey_type=survey_type
        )
        
        logger.info(f"Created {survey_type.value} survey for ticket {ticket_id}")
        return survey
    
    def submit_feedback(
        self,
        ticket_id: str,
        score: int,
        comment: Optional[str] = None,
        category: Optional[str] = None,
        survey_type: FeedbackType = FeedbackType.CSAT
    ) -> Dict[str, Any]:
        """
        Submit customer feedback
        
        Args:
            ticket_id: Ticket identifier
            score: Satisfaction score (1-5 for CSAT, 0-10 for NPS/CES)
            comment: Optional text feedback
            category: Category of feedback (e.g., 'resolution_time', 'agent_helpfulness')
            survey_type: Type of survey
            
        Returns:
            Feedback summary with analysis
        """
        try:
            # Validate score range
            if survey_type == FeedbackType.CSAT:
                if not 1 <= score <= 5:
                    raise ValueError("CSAT score must be between 1 and 5")
            else:  # NPS or CES
                if not 0 <= score <= 10:
                    raise ValueError("NPS/CES score must be between 0 and 10")
            
            # Create or update survey
            survey = self.create_survey(ticket_id, survey_type)
            survey.score = score
            survey.comment = comment
            survey.category = category
            survey.responded_at = datetime.now()
            
            # Analyze sentiment from comment
            if comment:
                survey.sentiment = self._analyze_sentiment(comment, score)
                survey.tags = self._extract_tags(comment)
            
            # Add NPS category
            if survey_type == FeedbackType.NPS:
                survey.category = self._categorize_nps(score).value
            
            # Store feedback
            self.feedback_data[ticket_id] = survey
            
            # Check for negative feedback that needs escalation
            if self._should_escalate(survey):
                self._trigger_escalation(survey)
            
            logger.info(f"Received feedback for ticket {ticket_id}: score={score}")
            
            # Invalidate analytics cache
            self.analytics_cache['last_updated'] = None
            
            return {
                'survey_id': survey.survey_id,
                'ticket_id': ticket_id,
                'score': score,
                'sentiment': survey.sentiment,
                'category': survey.category,
                'escalated': self._should_escalate(survey)
            }
            
        except Exception as e:
            logger.error(f"Error submitting feedback: {str(e)}")
            raise
    
    def get_csat_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Calculate CSAT metrics
        
        Args:
            start_date: Filter feedback after this date
            end_date: Filter feedback before this date
            
        Returns:
            CSAT metrics dictionary
        """
        csat_feedback = [
            f for f in self.feedback_data.values()
            if f.survey_type == FeedbackType.CSAT
            and f.score is not None
            and self._in_date_range(f, start_date, end_date)
        ]
        
        if not csat_feedback:
            return {'error': 'No CSAT data available'}
        
        scores = [f.score for f in csat_feedback]
        
        # CSAT is % of scores 4 or 5
        satisfied = len([s for s in scores if s >= 4])
        total = len(scores)
        csat_percentage = (satisfied / total * 100) if total > 0 else 0
        
        # Score distribution
        distribution = {i: scores.count(i) for i in range(1, 6)}
        
        return {
            'csat_score': round(csat_percentage, 2),
            'total_responses': total,
            'satisfied_count': satisfied,
            'average_score': round(statistics.mean(scores), 2),
            'median_score': statistics.median(scores),
            'distribution': distribution,
            'trend': self._calculate_trend(csat_feedback)
        }
    
    def get_nps_metrics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Calculate NPS (Net Promoter Score) metrics
        
        Args:
            start_date: Filter feedback after this date
            end_date: Filter feedback before this date
            
        Returns:
            NPS metrics dictionary
        """
        nps_feedback = [
            f for f in self.feedback_data.values()
            if f.survey_type == FeedbackType.NPS
            and f.score is not None
            and self._in_date_range(f, start_date, end_date)
        ]
        
        if not nps_feedback:
            return {'error': 'No NPS data available'}
        
        scores = [f.score for f in nps_feedback]
        total = len(scores)
        
        # Categorize responses
        detractors = len([s for s in scores if s <= 6])
        passives = len([s for s in scores if 7 <= s <= 8])
        promoters = len([s for s in scores if s >= 9])
        
        # NPS = % Promoters - % Detractors
        nps_score = ((promoters - detractors) / total * 100) if total > 0 else 0
        
        return {
            'nps_score': round(nps_score, 2),
            'total_responses': total,
            'promoters': promoters,
            'promoters_percentage': round(promoters / total * 100, 1) if total > 0 else 0,
            'passives': passives,
            'passives_percentage': round(passives / total * 100, 1) if total > 0 else 0,
            'detractors': detractors,
            'detractors_percentage': round(detractors / total * 100, 1) if total > 0 else 0,
            'average_score': round(statistics.mean(scores), 2),
            'trend': self._calculate_trend(nps_feedback)
        }
    
    def get_feedback_summary(
        self,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get comprehensive feedback summary for the last N days
        
        Args:
            days: Number of days to include
            
        Returns:
            Summary of all feedback metrics
        """
        start_date = datetime.now() - timedelta(days=days)
        
        csat_metrics = self.get_csat_metrics(start_date=start_date)
        nps_metrics = self.get_nps_metrics(start_date=start_date)
        
        # Get top issues from comments
        recent_feedback = [
            f for f in self.feedback_data.values()
            if f.responded_at and f.responded_at >= start_date
        ]
        
        # Sentiment breakdown
        sentiments = [f.sentiment for f in recent_feedback if f.sentiment]
        sentiment_dist = {
            'positive': sentiments.count('positive'),
            'neutral': sentiments.count('neutral'),
            'negative': sentiments.count('negative')
        }
        
        # Common tags
        all_tags = []
        for f in recent_feedback:
            all_tags.extend(f.tags)
        
        tag_counts = {}
        for tag in all_tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        
        top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'period_days': days,
            'total_feedback': len(recent_feedback),
            'csat': csat_metrics,
            'nps': nps_metrics,
            'sentiment_distribution': sentiment_dist,
            'top_issues': top_tags,
            'escalated_count': len([f for f in recent_feedback if self._should_escalate(f)])
        }
    
    def _analyze_sentiment(self, comment: str, score: int) -> str:
        """Analyze sentiment from comment and score"""
        # Simple rule-based sentiment (could use ML model)
        negative_words = ['bad', 'terrible', 'worst', 'awful', 'horrible', 'disappointed', 'frustrated', 'angry']
        positive_words = ['great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'helpful', 'quick', 'satisfied']
        
        comment_lower = comment.lower()
        
        # Check words
        has_negative = any(word in comment_lower for word in negative_words)
        has_positive = any(word in comment_lower for word in positive_words)
        
        # Combine with score
        if score <= 2 or has_negative:
            return 'negative'
        elif score >= 4 or has_positive:
            return 'positive'
        else:
            return 'neutral'
    
    def _extract_tags(self, comment: str) -> List[str]:
        """Extract relevant tags from comment"""
        tags = []
        comment_lower = comment.lower()
        
        # Common issue categories
        tag_keywords = {
            'response_time': ['slow', 'wait', 'long time', 'delayed'],
            'agent_helpfulness': ['helpful', 'friendly', 'rude', 'unprofessional'],
            'resolution': ['solved', 'fixed', 'resolved', 'unresolved', 'still broken'],
            'communication': ['explained', 'unclear', 'confusing', 'clear'],
            'system_issue': ['bug', 'error', 'broken', 'not working']
        }
        
        for tag, keywords in tag_keywords.items():
            if any(keyword in comment_lower for keyword in keywords):
                tags.append(tag)
        
        return tags
    
    def _categorize_nps(self, score: int) -> NPSCategory:
        """Categorize NPS score"""
        if score <= 6:
            return NPSCategory.DETRACTOR
        elif score <= 8:
            return NPSCategory.PASSIVE
        else:
            return NPSCategory.PROMOTER
    
    def _should_escalate(self, survey: FeedbackSurvey) -> bool:
        """Determine if feedback should be escalated"""
        if survey.score is None:
            return False
        
        # Escalate very negative feedback
        if survey.survey_type == FeedbackType.CSAT and survey.score <= 2:
            return True
        elif survey.survey_type == FeedbackType.NPS and survey.score <= 6:
            return True
        elif survey.sentiment == 'negative' and survey.comment:
            return True
        
        return False
    
    def _trigger_escalation(self, survey: FeedbackSurvey):
        """Trigger escalation for negative feedback"""
        logger.warning(f"Escalating negative feedback for ticket {survey.ticket_id}")
        # In production, this would:
        # - Create a follow-up ticket
        # - Notify management
        # - Add to review queue
        # - Send to quality assurance
    
    def _in_date_range(
        self,
        feedback: FeedbackSurvey,
        start_date: Optional[datetime],
        end_date: Optional[datetime]
    ) -> bool:
        """Check if feedback is within date range"""
        if not feedback.responded_at:
            return False
        
        if start_date and feedback.responded_at < start_date:
            return False
        if end_date and feedback.responded_at > end_date:
            return False
        
        return True
    
    def _calculate_trend(self, feedback_list: List[FeedbackSurvey]) -> str:
        """Calculate trend (improving, declining, stable)"""
        if len(feedback_list) < 2:
            return 'insufficient_data'
        
        # Sort by date
        sorted_feedback = sorted(feedback_list, key=lambda x: x.responded_at or datetime.min)
        
        # Compare first half vs second half
        mid = len(sorted_feedback) // 2
        first_half = [f.score for f in sorted_feedback[:mid] if f.score]
        second_half = [f.score for f in sorted_feedback[mid:] if f.score]
        
        if not first_half or not second_half:
            return 'insufficient_data'
        
        avg_first = statistics.mean(first_half)
        avg_second = statistics.mean(second_half)
        
        diff = avg_second - avg_first
        
        if diff > 0.3:
            return 'improving'
        elif diff < -0.3:
            return 'declining'
        else:
            return 'stable'


# Example usage
if __name__ == "__main__":
    manager = FeedbackManager()
    
    # Simulate collecting feedback
    print("=== Collecting Feedback ===")
    
    # CSAT feedback
    manager.submit_feedback(
        ticket_id="TKT-001",
        score=5,
        comment="Agent was very helpful and resolved my issue quickly!",
        category="resolution_time",
        survey_type=FeedbackType.CSAT
    )
    
    manager.submit_feedback(
        ticket_id="TKT-002",
        score=2,
        comment="Took too long to respond and the issue isn't fully resolved.",
        category="response_time",
        survey_type=FeedbackType.CSAT
    )
    
    # NPS feedback
    manager.submit_feedback(
        ticket_id="TKT-003",
        score=9,
        comment="Great service, would definitely recommend!",
        survey_type=FeedbackType.NPS
    )
    
    manager.submit_feedback(
        ticket_id="TKT-004",
        score=5,
        comment="Not satisfied with the experience.",
        survey_type=FeedbackType.NPS
    )
    
    # Get metrics
    print("\n=== CSAT Metrics ===")
    csat = manager.get_csat_metrics()
    print(f"CSAT Score: {csat['csat_score']}%")
    print(f"Average: {csat['average_score']}/5")
    print(f"Distribution: {csat['distribution']}")
    print(f"Trend: {csat['trend']}")
    
    print("\n=== NPS Metrics ===")
    nps = manager.get_nps_metrics()
    print(f"NPS Score: {nps['nps_score']}")
    print(f"Promoters: {nps['promoters']} ({nps['promoters_percentage']}%)")
    print(f"Passives: {nps['passives']} ({nps['passives_percentage']}%)")
    print(f"Detractors: {nps['detractors']} ({nps['detractors_percentage']}%)")
    
    print("\n=== Overall Summary ===")
    summary = manager.get_feedback_summary(days=30)
    print(f"Total Feedback: {summary['total_feedback']}")
    print(f"Sentiment: {summary['sentiment_distribution']}")
    print(f"Escalated: {summary['escalated_count']}")
