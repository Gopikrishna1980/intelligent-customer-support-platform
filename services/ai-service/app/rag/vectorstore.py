"""
Vector Store Manager for Qdrant operations.
"""
from typing import List, Dict, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue
)
from langchain_openai import OpenAIEmbeddings
from ..config import settings
from ..utils.cost_tracker import cost_tracker
import uuid


class VectorStoreManager:
    """Manage Qdrant vector store operations for RAG."""
    
    def __init__(self, client: QdrantClient, embeddings: OpenAIEmbeddings):
        """
        Initialize vector store manager.
        
        Args:
            client: Qdrant client instance
            embeddings: OpenAI embeddings instance
        """
        self.client = client
        self.embeddings = embeddings
        self.collection_name = settings.qdrant_collection
        self._ensure_collection()
    
    def _ensure_collection(self):
        """Ensure the collection exists, create if not."""
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if self.collection_name not in collection_names:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=settings.embedding_dimension,
                    distance=Distance.COSINE
                )
            )
    
    async def add_documents(
        self,
        documents: List[Dict[str, any]],
        batch_size: int = 100
    ) -> int:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of documents with 'content' and optional metadata
            batch_size: Batch size for uploads
            
        Returns:
            Number of documents added
        """
        points = []
        
        for doc in documents:
            # Generate embedding
            text = doc["content"]
            embedding = await self.embeddings.aembed_query(text)
            
            # Track embedding cost
            cost_tracker.track_embedding(text)
            
            # Create point
            point_id = str(uuid.uuid4())
            payload = {
                "content": text,
                "metadata": doc.get("metadata", {})
            }
            
            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload=payload
                )
            )
            
            # Upload in batches
            if len(points) >= batch_size:
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=points
                )
                points = []
        
        # Upload remaining points
        if points:
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
        
        return len(documents)
    
    async def search(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.7,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar documents in the vector store.
        
        Args:
            query: Search query text
            top_k: Number of results to return
            score_threshold: Minimum similarity score threshold
            filter_metadata: Optional metadata filters
            
        Returns:
            List of similar documents with scores
        """
        # Generate query embedding
        query_embedding = await self.embeddings.aembed_query(query)
        
        # Track embedding cost
        cost_tracker.track_embedding(query)
        
        # Build filter if metadata provided
        query_filter = None
        if filter_metadata:
            conditions = []
            for key, value in filter_metadata.items():
                conditions.append(
                    FieldCondition(
                        key=f"metadata.{key}",
                        match=MatchValue(value=value)
                    )
                )
            if conditions:
                query_filter = Filter(must=conditions)
        
        # Search
        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=top_k,
            score_threshold=score_threshold,
            query_filter=query_filter
        )
        
        # Format results
        documents = []
        for result in results:
            documents.append({
                "id": result.id,
                "content": result.payload["content"],
                "metadata": result.payload.get("metadata", {}),
                "score": result.score
            })
        
        return documents
    
    async def delete_documents(self, document_ids: List[str]) -> int:
        """
        Delete documents from the vector store.
        
        Args:
            document_ids: List of document IDs to delete
            
        Returns:
            Number of documents deleted
        """
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=document_ids
        )
        return len(document_ids)
    
    def get_collection_info(self) -> Dict:
        """
        Get information about the collection.
        
        Returns:
            Collection statistics
        """
        info = self.client.get_collection(self.collection_name)
        return {
            "name": info.config.params.vectors.size,
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
            "status": info.status
        }
    
    async def seed_knowledge_base(self):
        """Seed the knowledge base with sample documents."""
        sample_docs = [
            {
                "content": "To reset your password, click on 'Forgot Password' on the login page. Enter your email address and we'll send you a reset link. The link expires in 24 hours.",
                "metadata": {"category": "Account Management", "topic": "password_reset"}
            },
            {
                "content": "Billing cycles run from the 1st to the last day of each month. Invoices are generated on the 1st and payment is due within 15 days. Late payments incur a 5% penalty.",
                "metadata": {"category": "Billing", "topic": "billing_cycle"}
            },
            {
                "content": "If the application crashes, try clearing your cache and cookies. Go to Settings > Privacy > Clear Browsing Data. If the issue persists, reinstall the application.",
                "metadata": {"category": "Technical Support", "topic": "troubleshooting"}
            },
            {
                "content": "To upgrade your subscription plan, go to Account Settings > Subscription. Select your desired plan and confirm. Changes take effect immediately and you'll be prorated.",
                "metadata": {"category": "Account Management", "topic": "subscription"}
            },
            {
                "content": "Our refund policy allows returns within 30 days of purchase. Items must be unused and in original packaging. Processing takes 5-7 business days after we receive the item.",
                "metadata": {"category": "Billing", "topic": "refunds"}
            },
            {
                "content": "To enable two-factor authentication (2FA), go to Security Settings. Choose SMS or authenticator app. Scan the QR code or enter the code manually. Save your backup codes.",
                "metadata": {"category": "Account Management", "topic": "security"}
            },
            {
                "content": "If you're experiencing slow performance, check your internet connection speed. Close unnecessary browser tabs and applications. Clear your browser cache. Update to the latest version.",
                "metadata": {"category": "Technical Support", "topic": "performance"}
            },
            {
                "content": "To contact a human agent, you can: 1) Reply 'speak to agent' in chat, 2) Call our hotline at 1-800-SUPPORT, 3) Email support@company.com. Average response time is 2-4 hours.",
                "metadata": {"category": "General Inquiry", "topic": "contact"}
            }
        ]
        
        await self.add_documents(sample_docs)
        return len(sample_docs)
