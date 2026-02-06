"""
Knowledge Base Management with Semantic Search
Stores and retrieves support articles using vector similarity
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import logging
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class KnowledgeBase:
    """
    Knowledge base system with semantic search capabilities.
    Stores articles, FAQs, and solutions with vector embeddings for intelligent retrieval.
    """
    
    def __init__(
        self,
        qdrant_host: str = "localhost",
        qdrant_port: int = 6333,
        collection_name: str = "knowledge_base"
    ):
        self.client = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.collection_name = collection_name
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.embedding_dim = 384
        
        self._initialize_collection()
    
    def _initialize_collection(self):
        """Initialize Qdrant collection for knowledge base"""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedding_dim,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
            else:
                logger.info(f"Collection {self.collection_name} already exists")
                
        except Exception as e:
            logger.error(f"Error initializing collection: {str(e)}")
            raise
    
    def add_article(
        self,
        title: str,
        content: str,
        category: str,
        tags: List[str] = None,
        author: str = "System",
        status: str = "published"
    ) -> str:
        """
        Add a new knowledge base article
        
        Args:
            title: Article title
            content: Article content (supports markdown)
            category: Article category
            tags: List of tags for filtering
            author: Author name
            status: published, draft, archived
            
        Returns:
            Article ID
        """
        try:
            article_id = str(uuid.uuid4())
            
            # Generate embedding from title + content
            text_for_embedding = f"{title} {content}"
            embedding = self.embedding_model.encode(text_for_embedding).tolist()
            
            # Create metadata
            metadata = {
                "article_id": article_id,
                "title": title,
                "content": content,
                "category": category,
                "tags": tags or [],
                "author": author,
                "status": status,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "view_count": 0,
                "helpful_count": 0
            }
            
            # Store in Qdrant
            point = PointStruct(
                id=article_id,
                vector=embedding,
                payload=metadata
            )
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.info(f"Added article: {title} (ID: {article_id})")
            return article_id
            
        except Exception as e:
            logger.error(f"Error adding article: {str(e)}")
            raise
    
    def search_articles(
        self,
        query: str,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 5,
        min_score: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        Search knowledge base using semantic similarity
        
        Args:
            query: Search query
            category: Filter by category
            tags: Filter by tags
            limit: Maximum number of results
            min_score: Minimum similarity score (0-1)
            
        Returns:
            List of matching articles with relevance scores
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode(query).tolist()
            
            # Build filter if needed
            search_filter = None
            if category or tags:
                conditions = []
                
                if category:
                    conditions.append(
                        FieldCondition(
                            key="category",
                            match=MatchValue(value=category)
                        )
                    )
                
                # Only published articles
                conditions.append(
                    FieldCondition(
                        key="status",
                        match=MatchValue(value="published")
                    )
                )
                
                if conditions:
                    search_filter = Filter(must=conditions)
            
            # Search
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=search_filter,
                limit=limit,
                score_threshold=min_score
            )
            
            # Format results
            articles = []
            for result in results:
                article = result.payload.copy()
                article['relevance_score'] = result.score
                article['article_id'] = result.id
                articles.append(article)
            
            logger.info(f"Found {len(articles)} articles for query: {query}")
            return articles
            
        except Exception as e:
            logger.error(f"Error searching articles: {str(e)}")
            return []
    
    def get_article(self, article_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific article by ID"""
        try:
            result = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[article_id]
            )
            
            if result:
                article = result[0].payload
                article['article_id'] = result[0].id
                
                # Increment view count
                self._increment_view_count(article_id)
                
                return article
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving article: {str(e)}")
            return None
    
    def update_article(
        self,
        article_id: str,
        **updates
    ) -> bool:
        """Update an existing article"""
        try:
            # Get current article
            current = self.get_article(article_id)
            if not current:
                logger.warning(f"Article not found: {article_id}")
                return False
            
            # Update fields
            for key, value in updates.items():
                if key in current:
                    current[key] = value
            
            current['updated_at'] = datetime.now().isoformat()
            
            # Regenerate embedding if content changed
            if 'title' in updates or 'content' in updates:
                text_for_embedding = f"{current['title']} {current['content']}"
                embedding = self.embedding_model.encode(text_for_embedding).tolist()
            else:
                # Retrieve old embedding
                old_point = self.client.retrieve(
                    collection_name=self.collection_name,
                    ids=[article_id]
                )[0]
                embedding = old_point.vector
            
            # Update in Qdrant
            point = PointStruct(
                id=article_id,
                vector=embedding,
                payload=current
            )
            
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.info(f"Updated article: {article_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating article: {str(e)}")
            return False
    
    def delete_article(self, article_id: str) -> bool:
        """Delete an article"""
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=[article_id]
            )
            logger.info(f"Deleted article: {article_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting article: {str(e)}")
            return False
    
    def suggest_articles_for_ticket(
        self,
        ticket_description: str,
        category: str,
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Suggest relevant KB articles for a support ticket
        
        Args:
            ticket_description: Description of the issue
            category: Ticket category
            limit: Number of suggestions
            
        Returns:
            List of suggested articles
        """
        return self.search_articles(
            query=ticket_description,
            category=category,
            limit=limit,
            min_score=0.4
        )
    
    def _increment_view_count(self, article_id: str):
        """Increment article view count"""
        try:
            article = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[article_id]
            )[0]
            
            payload = article.payload
            payload['view_count'] = payload.get('view_count', 0) + 1
            
            self.client.set_payload(
                collection_name=self.collection_name,
                payload=payload,
                points=[article_id]
            )
            
        except Exception as e:
            logger.error(f"Error incrementing view count: {str(e)}")
    
    def mark_helpful(self, article_id: str):
        """Mark article as helpful (increment counter)"""
        try:
            article = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[article_id]
            )[0]
            
            payload = article.payload
            payload['helpful_count'] = payload.get('helpful_count', 0) + 1
            
            self.client.set_payload(
                collection_name=self.collection_name,
                payload=payload,
                points=[article_id]
            )
            
            logger.info(f"Marked article {article_id} as helpful")
            
        except Exception as e:
            logger.error(f"Error marking helpful: {str(e)}")
    
    def get_popular_articles(
        self,
        category: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get most viewed/helpful articles"""
        try:
            # This is a simplified version - in production you'd use scroll/pagination
            # For now, retrieve all and sort
            all_articles = []
            
            offset = None
            while True:
                results = self.client.scroll(
                    collection_name=self.collection_name,
                    limit=100,
                    offset=offset
                )
                
                points, next_offset = results
                
                for point in points:
                    article = point.payload
                    article['article_id'] = point.id
                    
                    if category is None or article.get('category') == category:
                        if article.get('status') == 'published':
                            all_articles.append(article)
                
                if next_offset is None:
                    break
                offset = next_offset
            
            # Sort by views + helpful count
            all_articles.sort(
                key=lambda x: x.get('view_count', 0) + x.get('helpful_count', 0) * 2,
                reverse=True
            )
            
            return all_articles[:limit]
            
        except Exception as e:
            logger.error(f"Error getting popular articles: {str(e)}")
            return []


# Example usage
if __name__ == "__main__":
    kb = KnowledgeBase()
    
    # Add sample articles
    print("Adding sample articles...")
    
    article1_id = kb.add_article(
        title="How to Reset Your Password",
        content="""
# Password Reset Guide

If you've forgotten your password, follow these steps:

1. Go to the login page
2. Click "Forgot Password"
3. Enter your email address
4. Check your email for a reset link
5. Click the link and enter your new password

**Important**: Passwords must be at least 8 characters and include uppercase, lowercase, and numbers.
""",
        category="account_access",
        tags=["password", "login", "security"]
    )
    
    article2_id = kb.add_article(
        title="Payment Declined - Common Causes",
        content="""
# Why Payments Get Declined

Common reasons for payment failures:

1. **Insufficient Funds**: Check your account balance
2. **Expired Card**: Verify card expiration date
3. **Incorrect CVV**: Double-check security code
4. **Billing Address Mismatch**: Ensure address matches bank records
5. **Card Restrictions**: Some cards don't allow international transactions

If none of these apply, contact your bank or try a different payment method.
""",
        category="billing",
        tags=["payment", "billing", "credit-card"]
    )
    
    # Search for articles
    print("\nSearching for 'cannot login'...")
    results = kb.search_articles("cannot login", limit=3)
    
    for result in results:
        print(f"\nTitle: {result['title']}")
        print(f"Category: {result['category']}")
        print(f"Relevance: {result['relevance_score']:.2f}")
        print(f"Preview: {result['content'][:100]}...")
    
    # Suggest articles for a ticket
    print("\nSuggesting articles for payment issue...")
    suggestions = kb.suggest_articles_for_ticket(
        ticket_description="My credit card payment is being declined",
        category="billing"
    )
    
    for suggestion in suggestions:
        print(f"\nSuggested: {suggestion['title']}")
        print(f"Relevance: {suggestion['relevance_score']:.2f}")
    
    # Mark as helpful
    if suggestions:
        kb.mark_helpful(suggestions[0]['article_id'])
        print(f"\nMarked article as helpful")
