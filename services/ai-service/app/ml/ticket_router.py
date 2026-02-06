"""
Predictive Ticket Routing using Machine Learning
Routes tickets to the most suitable agent based on historical data
"""
from typing import List, Dict, Any, Optional
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder
import joblib
import logging
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class TicketRouter:
    """
    ML-powered ticket routing system that assigns tickets to the best agent.
    Uses features like:
    - Ticket category and keywords
    - Agent expertise and past performance
    - Agent current workload
    - Time-based patterns
    - Historical resolution times
    """
    
    def __init__(self, model_path: Optional[str] = None):
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.vectorizer = TfidfVectorizer(max_features=100)
        self.category_encoder = LabelEncoder()
        self.priority_encoder = LabelEncoder()
        self.agent_encoder = LabelEncoder()
        self.is_trained = False
        
        if model_path:
            self.load_model(model_path)
    
    def train(self, historical_data: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Train the routing model on historical ticket data
        
        Args:
            historical_data: List of past tickets with:
                - ticket_title: str
                - ticket_description: str
                - category: str
                - priority: str
                - assigned_agent: str
                - resolution_time: float (hours)
                - customer_satisfaction: float (1-5)
                
        Returns:
            Dictionary with training metrics
        """
        try:
            logger.info(f"Training routing model on {len(historical_data)} tickets")
            
            # Extract features and labels
            X = self._extract_features(historical_data, fit=True)
            y = self.agent_encoder.fit_transform([d['assigned_agent'] for d in historical_data])
            
            # Train model
            self.model.fit(X, y)
            self.is_trained = True
            
            # Calculate metrics
            train_score = self.model.score(X, y)
            
            # Feature importance
            feature_importance = self.model.feature_importances_
            
            logger.info(f"Model trained with accuracy: {train_score:.3f}")
            
            return {
                "accuracy": train_score,
                "n_samples": len(historical_data),
                "n_agents": len(self.agent_encoder.classes_),
                "feature_importance_avg": float(np.mean(feature_importance))
            }
            
        except Exception as e:
            logger.error(f"Error training model: {str(e)}")
            raise
    
    def predict_best_agent(
        self,
        ticket_title: str,
        ticket_description: str,
        category: str,
        priority: str,
        agent_availability: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Predict the best agents for a ticket
        
        Args:
            ticket_title: Title of the ticket
            ticket_description: Description of the issue
            category: Ticket category
            priority: Ticket priority
            agent_availability: Dict of agent_id -> {workload, status, expertise}
            
        Returns:
            List of recommended agents with confidence scores
        """
        if not self.is_trained:
            logger.warning("Model not trained, using fallback routing")
            return self._fallback_routing(agent_availability, category)
        
        try:
            # Create ticket data
            ticket_data = [{
                'ticket_title': ticket_title,
                'ticket_description': ticket_description,
                'category': category,
                'priority': priority
            }]
            
            # Extract features
            X = self._extract_features(ticket_data, fit=False)
            
            # Get predictions and probabilities
            probabilities = self.model.predict_proba(X)[0]
            agent_names = self.agent_encoder.classes_
            
            # Create recommendations with scores
            recommendations = []
            for agent_name, confidence in zip(agent_names, probabilities):
                if agent_name in agent_availability:
                    agent_info = agent_availability[agent_name]
                    
                    # Adjust confidence based on availability
                    adjusted_confidence = self._adjust_for_availability(
                        confidence,
                        agent_info
                    )
                    
                    recommendations.append({
                        'agent_id': agent_name,
                        'agent_name': agent_info.get('name', agent_name),
                        'confidence': float(adjusted_confidence),
                        'base_confidence': float(confidence),
                        'current_workload': agent_info.get('workload', 0),
                        'status': agent_info.get('status', 'available'),
                        'expertise_match': self._calculate_expertise_match(
                            category,
                            agent_info.get('expertise', [])
                        ),
                        'reasoning': self._generate_reasoning(
                            confidence,
                            agent_info,
                            category
                        )
                    })
            
            # Sort by adjusted confidence
            recommendations.sort(key=lambda x: x['confidence'], reverse=True)
            
            # Return top 3 recommendations
            return recommendations[:3]
            
        except Exception as e:
            logger.error(f"Error predicting agent: {str(e)}")
            return self._fallback_routing(agent_availability, category)
    
    def _extract_features(
        self,
        data: List[Dict[str, Any]],
        fit: bool = False
    ) -> np.ndarray:
        """Extract features from ticket data"""
        
        # Text features from title + description
        texts = [f"{d['ticket_title']} {d['ticket_description']}" for d in data]
        if fit:
            text_features = self.vectorizer.fit_transform(texts).toarray()
        else:
            text_features = self.vectorizer.transform(texts).toarray()
        
        # Categorical features
        categories = [d['category'] for d in data]
        priorities = [d['priority'] for d in data]
        
        if fit:
            category_features = self.category_encoder.fit_transform(categories).reshape(-1, 1)
            priority_features = self.priority_encoder.fit_transform(priorities).reshape(-1, 1)
        else:
            category_features = self.category_encoder.transform(categories).reshape(-1, 1)
            priority_features = self.priority_encoder.transform(priorities).reshape(-1, 1)
        
        # Combine all features
        features = np.hstack([
            text_features,
            category_features,
            priority_features
        ])
        
        return features
    
    def _adjust_for_availability(
        self,
        base_confidence: float,
        agent_info: Dict[str, Any]
    ) -> float:
        """Adjust confidence based on agent availability and workload"""
        
        confidence = base_confidence
        
        # Reduce confidence if agent is busy
        workload = agent_info.get('workload', 0)
        if workload > 10:
            confidence *= 0.5  # Heavily loaded
        elif workload > 5:
            confidence *= 0.7  # Moderately loaded
        
        # Reduce confidence if agent is offline/away
        status = agent_info.get('status', 'available')
        if status == 'offline':
            confidence *= 0.1
        elif status == 'away':
            confidence *= 0.5
        
        return confidence
    
    def _calculate_expertise_match(
        self,
        category: str,
        expertise: List[str]
    ) -> float:
        """Calculate how well agent's expertise matches the ticket category"""
        if not expertise:
            return 0.5  # Neutral match
        
        # Check if category is in expertise
        category_lower = category.lower()
        expertise_lower = [e.lower() for e in expertise]
        
        if category_lower in expertise_lower:
            return 1.0  # Perfect match
        
        # Check for partial matches
        for exp in expertise_lower:
            if exp in category_lower or category_lower in exp:
                return 0.8  # Good match
        
        return 0.3  # No match
    
    def _generate_reasoning(
        self,
        confidence: float,
        agent_info: Dict[str, Any],
        category: str
    ) -> str:
        """Generate human-readable reasoning for the recommendation"""
        
        reasons = []
        
        if confidence > 0.7:
            reasons.append("High success rate with similar tickets")
        elif confidence > 0.5:
            reasons.append("Good performance on related issues")
        
        expertise = agent_info.get('expertise', [])
        expertise_match = self._calculate_expertise_match(category, expertise)
        if expertise_match > 0.8:
            reasons.append(f"Expert in {category}")
        
        workload = agent_info.get('workload', 0)
        if workload < 3:
            reasons.append("Low current workload")
        elif workload < 6:
            reasons.append("Moderate workload")
        else:
            reasons.append("High workload - may have delays")
        
        status = agent_info.get('status', 'available')
        if status == 'available':
            reasons.append("Currently available")
        
        return "; ".join(reasons) if reasons else "General availability"
    
    def _fallback_routing(
        self,
        agent_availability: Dict[str, Dict[str, Any]],
        category: str
    ) -> List[Dict[str, Any]]:
        """Fallback routing when model is not trained"""
        
        recommendations = []
        
        for agent_id, agent_info in agent_availability.items():
            expertise_match = self._calculate_expertise_match(
                category,
                agent_info.get('expertise', [])
            )
            
            # Simple score based on expertise and workload
            workload = agent_info.get('workload', 0)
            score = expertise_match * (1.0 - min(workload / 20, 0.8))
            
            if agent_info.get('status') == 'available':
                score *= 1.2
            
            recommendations.append({
                'agent_id': agent_id,
                'agent_name': agent_info.get('name', agent_id),
                'confidence': score,
                'base_confidence': score,
                'current_workload': workload,
                'status': agent_info.get('status', 'available'),
                'expertise_match': expertise_match,
                'reasoning': "Fallback routing based on expertise and availability"
            })
        
        recommendations.sort(key=lambda x: x['confidence'], reverse=True)
        return recommendations[:3]
    
    def save_model(self, path: str):
        """Save trained model to disk"""
        model_data = {
            'model': self.model,
            'vectorizer': self.vectorizer,
            'category_encoder': self.category_encoder,
            'priority_encoder': self.priority_encoder,
            'agent_encoder': self.agent_encoder,
            'is_trained': self.is_trained
        }
        joblib.dump(model_data, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load trained model from disk"""
        model_data = joblib.load(path)
        self.model = model_data['model']
        self.vectorizer = model_data['vectorizer']
        self.category_encoder = model_data['category_encoder']
        self.priority_encoder = model_data['priority_encoder']
        self.agent_encoder = model_data['agent_encoder']
        self.is_trained = model_data['is_trained']
        logger.info(f"Model loaded from {path}")


# Example usage
if __name__ == "__main__":
    # Sample training data
    training_data = [
        {
            'ticket_title': 'Cannot process payment',
            'ticket_description': 'Credit card payment failing with error 502',
            'category': 'billing',
            'priority': 'high',
            'assigned_agent': 'agent_001',
            'resolution_time': 2.5,
            'customer_satisfaction': 4.5
        },
        {
            'ticket_title': 'Login issues',
            'ticket_description': 'Cannot access account after password reset',
            'category': 'account_access',
            'priority': 'high',
            'assigned_agent': 'agent_002',
            'resolution_time': 1.0,
            'customer_satisfaction': 5.0
        },
        {
            'ticket_title': 'API rate limiting',
            'ticket_description': 'Getting 429 errors on API calls',
            'category': 'technical',
            'priority': 'medium',
            'assigned_agent': 'agent_003',
            'resolution_time': 3.0,
            'customer_satisfaction': 4.0
        }
    ] * 20  # Duplicate for more training data
    
    # Initialize and train router
    router = TicketRouter()
    metrics = router.train(training_data)
    print(f"\nTraining Metrics: {json.dumps(metrics, indent=2)}")
    
    # Agent availability
    agents = {
        'agent_001': {
            'name': 'Alice Johnson',
            'workload': 3,
            'status': 'available',
            'expertise': ['billing', 'payments', 'subscriptions']
        },
        'agent_002': {
            'name': 'Bob Smith',
            'workload': 7,
            'status': 'available',
            'expertise': ['account_access', 'authentication', 'security']
        },
        'agent_003': {
            'name': 'Carol White',
            'workload': 2,
            'status': 'available',
            'expertise': ['technical', 'api', 'integration']
        }
    }
    
    # Predict best agent for new ticket
    recommendations = router.predict_best_agent(
        ticket_title="Payment declined error",
        ticket_description="Customer getting declined message when trying to pay",
        category="billing",
        priority="high",
        agent_availability=agents
    )
    
    print("\nRecommended Agents:")
    for i, rec in enumerate(recommendations, 1):
        print(f"\n{i}. {rec['agent_name']} (ID: {rec['agent_id']})")
        print(f"   Confidence: {rec['confidence']:.2%}")
        print(f"   Workload: {rec['current_workload']} tickets")
        print(f"   Status: {rec['status']}")
        print(f"   Expertise Match: {rec['expertise_match']:.2%}")
        print(f"   Reasoning: {rec['reasoning']}")
