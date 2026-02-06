"""
File Attachment Management with GCP Cloud Storage and Vision AI
Handles file uploads, storage, and automatic image analysis
"""
from typing import Dict, List, Optional, Any, BinaryIO
from datetime import datetime, timedelta
import uuid
import mimetypes
import io
import logging
from enum import Enum
from google.cloud import storage
from PIL import Image

logger = logging.getLogger(__name__)


class FileType(Enum):
    """Supported file types"""
    IMAGE = "image"
    PDF = "pdf"
    DOCUMENT = "document"
    VIDEO = "video"
    AUDIO = "audio"
    OTHER = "other"


class FileManager:
    """
    Manages file attachments for support tickets.
    Integrates with GCP Cloud Storage for file persistence.
    Includes Vision AI for automatic image analysis.
    """
    
    # Maximum file sizes (in bytes)
    MAX_FILE_SIZE = {
        FileType.IMAGE: 10 * 1024 * 1024,      # 10 MB
        FileType.PDF: 25 * 1024 * 1024,        # 25 MB
        FileType.DOCUMENT: 25 * 1024 * 1024,   # 25 MB
        FileType.VIDEO: 100 * 1024 * 1024,     # 100 MB
        FileType.AUDIO: 50 * 1024 * 1024,      # 50 MB
        FileType.OTHER: 10 * 1024 * 1024       # 10 MB
    }
    
    # Allowed MIME types
    ALLOWED_MIMETYPES = {
        FileType.IMAGE: ['image/jpeg', 'image/png', 'image/gif', 'image/webp'],
        FileType.PDF: ['application/pdf'],
        FileType.DOCUMENT: [
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'text/plain'
        ],
        FileType.VIDEO: ['video/mp4', 'video/mpeg', 'video/quicktime'],
        FileType.AUDIO: ['audio/mpeg', 'audio/wav', 'audio/ogg']
    }
    
    def __init__(
        self,
        bucket_name: str = "support-platform-attachments",
        project_id: Optional[str] = None
    ):
        """
        Initialize file manager
        
        Args:
            bucket_name: GCP Cloud Storage bucket name
            project_id: GCP project ID
        """
        self.bucket_name = bucket_name
        self.project_id = project_id
        
        # Initialize GCP clients (in production)
        # self.storage_client = storage.Client(project=project_id)
        # self.vision_client = vision.ImageAnnotatorClient()
        
        # For demo purposes, use local storage
        self.local_storage: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"FileManager initialized with bucket: {bucket_name}")
    
    def upload_file(
        self,
        file: BinaryIO,
        filename: str,
        ticket_id: str,
        uploaded_by: str,
        content_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload a file attachment
        
        Args:
            file: File object or bytes
            filename: Original filename
            ticket_id: Associated ticket ID
            uploaded_by: User who uploaded
            content_type: MIME type (auto-detected if not provided)
            
        Returns:
            Dictionary with file metadata
        """
        try:
            # Read file content
            file_content = file.read() if hasattr(file, 'read') else file
            file_size = len(file_content)
            
            # Detect content type
            if not content_type:
                content_type, _ = mimetypes.guess_type(filename)
                content_type = content_type or 'application/octet-stream'
            
            # Determine file type
            file_type = self._get_file_type(content_type)
            
            # Validate file size
            max_size = self.MAX_FILE_SIZE.get(file_type, self.MAX_FILE_SIZE[FileType.OTHER])
            if file_size > max_size:
                raise ValueError(f"File size {file_size} exceeds maximum {max_size} bytes")
            
            # Validate MIME type
            if not self._is_allowed_mimetype(content_type, file_type):
                raise ValueError(f"File type {content_type} not allowed")
            
            # Generate unique file ID and path
            file_id = str(uuid.uuid4())
            timestamp = datetime.now().strftime("%Y/%m/%d")
            file_path = f"{timestamp}/{ticket_id}/{file_id}_{filename}"
            
            # Upload to GCP Cloud Storage (in production)
            # blob = self.storage_client.bucket(self.bucket_name).blob(file_path)
            # blob.upload_from_string(file_content, content_type=content_type)
            # public_url = blob.public_url
            
            # For demo, store locally
            public_url = f"https://storage.googleapis.com/{self.bucket_name}/{file_path}"
            
            # Create metadata
            metadata = {
                'file_id': file_id,
                'filename': filename,
                'original_filename': filename,
                'content_type': content_type,
                'file_type': file_type.value,
                'file_size': file_size,
                'file_path': file_path,
                'public_url': public_url,
                'ticket_id': ticket_id,
                'uploaded_by': uploaded_by,
                'uploaded_at': datetime.now().isoformat(),
                'is_deleted': False
            }
            
            # Analyze image if it's an image file
            if file_type == FileType.IMAGE:
                analysis = self._analyze_image(file_content)
                metadata['image_analysis'] = analysis
            
            # Store metadata
            self.local_storage[file_id] = metadata
            
            logger.info(f"File uploaded: {filename} ({file_size} bytes) for ticket {ticket_id}")
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error uploading file: {str(e)}")
            raise
    
    def get_file(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get file metadata by ID"""
        return self.local_storage.get(file_id)
    
    def get_ticket_files(self, ticket_id: str) -> List[Dict[str, Any]]:
        """Get all files for a ticket"""
        return [
            file_data for file_data in self.local_storage.values()
            if file_data['ticket_id'] == ticket_id and not file_data['is_deleted']
        ]
    
    def delete_file(self, file_id: str) -> bool:
        """
        Soft delete a file (mark as deleted, don't actually remove)
        
        Args:
            file_id: File ID to delete
            
        Returns:
            True if successful
        """
        if file_id not in self.local_storage:
            logger.warning(f"File {file_id} not found")
            return False
        
        # In production, delete from GCP Cloud Storage
        # blob = self.storage_client.bucket(self.bucket_name).blob(file_path)
        # blob.delete()
        
        # Mark as deleted
        self.local_storage[file_id]['is_deleted'] = True
        self.local_storage[file_id]['deleted_at'] = datetime.now().isoformat()
        
        logger.info(f"File {file_id} marked as deleted")
        return True
    
    def generate_signed_url(
        self,
        file_id: str,
        expiration_minutes: int = 60
    ) -> Optional[str]:
        """
        Generate a signed URL for temporary file access
        
        Args:
            file_id: File ID
            expiration_minutes: URL expiration time
            
        Returns:
            Signed URL or None
        """
        file_data = self.get_file(file_id)
        if not file_data:
            return None
        
        # In production, generate signed URL from GCP
        # blob = self.storage_client.bucket(self.bucket_name).blob(file_data['file_path'])
        # url = blob.generate_signed_url(expiration=timedelta(minutes=expiration_minutes))
        
        # For demo, return public URL
        url = file_data['public_url']
        
        logger.info(f"Generated signed URL for file {file_id}")
        return url
    
    def _analyze_image(self, image_data: bytes) -> Dict[str, Any]:
        """
        Analyze image using Vision AI to detect issues
        
        Args:
            image_data: Image bytes
            
        Returns:
            Analysis results
        """
        try:
            # In production, use Google Cloud Vision API
            # from google.cloud import vision
            # client = vision.ImageAnnotatorClient()
            # image = vision.Image(content=image_data)
            # response = client.annotate_image({
            #     'image': image,
            #     'features': [
            #         {'type_': vision.Feature.Type.LABEL_DETECTION},
            #         {'type_': vision.Feature.Type.TEXT_DETECTION},
            #         {'type_': vision.Feature.Type.SAFE_SEARCH_DETECTION}
            #     ]
            # })
            
            # For demo, perform basic image analysis with PIL
            image = Image.open(io.BytesIO(image_data))
            
            analysis = {
                'dimensions': {
                    'width': image.width,
                    'height': image.height
                },
                'format': image.format,
                'mode': image.mode,
                'detected_labels': self._mock_label_detection(image),
                'detected_text': None,  # Would use OCR in production
                'safe_search': {
                    'adult': 'VERY_UNLIKELY',
                    'violence': 'VERY_UNLIKELY'
                },
                'analysis_timestamp': datetime.now().isoformat()
            }
            
            # Auto-categorize based on labels
            analysis['suggested_category'] = self._suggest_category_from_labels(
                analysis['detected_labels']
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing image: {str(e)}")
            return {
                'error': str(e),
                'analysis_timestamp': datetime.now().isoformat()
            }
    
    def _mock_label_detection(self, image: Image.Image) -> List[Dict[str, Any]]:
        """Mock label detection (in production, use Vision AI)"""
        # This is a placeholder - in production would use actual AI
        return [
            {'description': 'error_message', 'score': 0.95},
            {'description': 'screenshot', 'score': 0.92},
            {'description': 'computer_screen', 'score': 0.88}
        ]
    
    def _suggest_category_from_labels(self, labels: List[Dict[str, Any]]) -> Optional[str]:
        """Suggest ticket category based on image labels"""
        if not labels:
            return None
        
        # Category mapping based on detected objects/text
        category_keywords = {
            'billing': ['invoice', 'payment', 'credit_card', 'receipt'],
            'technical': ['error', 'bug', 'crash', 'screenshot', 'code'],
            'account': ['login', 'password', 'profile', 'settings'],
            'general': ['question', 'information', 'help']
        }
        
        label_descriptions = [l['description'].lower() for l in labels]
        
        for category, keywords in category_keywords.items():
            if any(keyword in ' '.join(label_descriptions) for keyword in keywords):
                return category
        
        return 'general'
    
    def _get_file_type(self, content_type: str) -> FileType:
        """Determine file type from MIME type"""
        if content_type.startswith('image/'):
            return FileType.IMAGE
        elif content_type == 'application/pdf':
            return FileType.PDF
        elif content_type.startswith('video/'):
            return FileType.VIDEO
        elif content_type.startswith('audio/'):
            return FileType.AUDIO
        elif content_type in self.ALLOWED_MIMETYPES[FileType.DOCUMENT]:
            return FileType.DOCUMENT
        else:
            return FileType.OTHER
    
    def _is_allowed_mimetype(self, content_type: str, file_type: FileType) -> bool:
        """Check if MIME type is allowed"""
        allowed = self.ALLOWED_MIMETYPES.get(file_type, [])
        return content_type in allowed or file_type == FileType.OTHER
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage usage statistics"""
        total_files = len(self.local_storage)
        active_files = len([f for f in self.local_storage.values() if not f['is_deleted']])
        total_size = sum(f['file_size'] for f in self.local_storage.values() if not f['is_deleted'])
        
        # File type breakdown
        type_breakdown = {}
        for file_data in self.local_storage.values():
            if not file_data['is_deleted']:
                file_type = file_data['file_type']
                type_breakdown[file_type] = type_breakdown.get(file_type, 0) + 1
        
        return {
            'total_files': total_files,
            'active_files': active_files,
            'deleted_files': total_files - active_files,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'type_breakdown': type_breakdown,
            'average_file_size_mb': round((total_size / active_files) / (1024 * 1024), 2) if active_files > 0 else 0
        }


# Example usage
if __name__ == "__main__":
    import json
    
    manager = FileManager()
    
    # Simulate file upload
    print("=== File Upload Test ===")
    
    # Create a dummy image file
    image = Image.new('RGB', (800, 600), color='red')
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    buffer.seek(0)
    
    # Upload file
    result = manager.upload_file(
        file=buffer,
        filename="error_screenshot.png",
        ticket_id="TKT-001",
        uploaded_by="customer_123",
        content_type="image/png"
    )
    
    print(f"\nUploaded file:")
    print(json.dumps(result, indent=2))
    
    # Get file metadata
    print("\n=== Get File Metadata ===")
    file_data = manager.get_file(result['file_id'])
    print(f"Filename: {file_data['filename']}")
    print(f"Size: {file_data['file_size']} bytes")
    print(f"Type: {file_data['file_type']}")
    
    if 'image_analysis' in file_data:
        print(f"\nImage Analysis:")
        print(f"  Dimensions: {file_data['image_analysis']['dimensions']}")
        print(f"  Detected Labels: {file_data['image_analysis']['detected_labels']}")
        print(f"  Suggested Category: {file_data['image_analysis']['suggested_category']}")
    
    # Get ticket files
    print("\n=== Ticket Files ===")
    ticket_files = manager.get_ticket_files("TKT-001")
    print(f"Found {len(ticket_files)} files for ticket TKT-001")
    
    # Storage stats
    print("\n=== Storage Statistics ===")
    stats = manager.get_storage_stats()
    print(json.dumps(stats, indent=2))
    
    # Generate signed URL
    print("\n=== Signed URL ===")
    url = manager.generate_signed_url(result['file_id'], expiration_minutes=30)
    print(f"Temporary URL: {url}")
