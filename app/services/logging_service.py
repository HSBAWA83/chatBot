import logging
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path

from sqlalchemy import create_engine, Column, String, DateTime, Text, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.utils.config import Config

Base = declarative_base()

class ChatLog(Base):
    __tablename__ = "chat_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(String(100), nullable=False, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    log_type = Column(String(20), nullable=False)  # 'request', 'response', 'error'
    content = Column(Text)
    log_metadata = Column(Text)  # JSON string
    response_time = Column(Float)
    tokens_used = Column(Integer)

class LoggingService:
    def __init__(self):
        self.config = Config()
        self.engine = create_engine(self.config.database_url)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

        # Setup file logging
        self._setup_file_logging()

    def _setup_file_logging(self):
        """Setup file-based logging"""
        log_dir = Path(self.config.log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.config.log_file),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)

    async def log_request(
            self,
            session_id: str,
            user_id: str,
            message: str,
            metadata: Optional[Dict[str, Any]] = None
    ):
        """Log user request"""
        try:
            log_entry = ChatLog(
                session_id=session_id,
                user_id=user_id,
                log_type="request",
                content=message,
                log_metadata=json.dumps(metadata or {}),
                timestamp=datetime.utcnow()
            )

            self.session.add(log_entry)
            self.session.commit()

            # File logging
            self.logger.info(
                f"Request - Session: {session_id}, User: {user_id}, "
                f"Message: {message[:100]}..."
            )

        except Exception as e:
            self.logger.error(f"Error logging request: {str(e)}")
            self.session.rollback()

    async def log_response(
            self,
            session_id: str,
            response: str,
            metadata: Optional[Dict[str, Any]] = None,
            response_time: Optional[float] = None,
            tokens_used: Optional[int] = None
    ):
        """Log assistant response"""
        try:
            log_entry = ChatLog(
                session_id=session_id,
                user_id="system",  # Responses are from system
                log_type="response",
                content=response,
                log_metadata=json.dumps(metadata or {}),
                response_time=response_time,
                tokens_used=tokens_used,
                timestamp=datetime.utcnow()
            )

            self.session.add(log_entry)
            self.session.commit()

            # File logging
            self.logger.info(
                f"Response - Session: {session_id}, "
                f"Response: {response[:100]}..., "
                f"Time: {response_time}s"
            )

        except Exception as e:
            self.logger.error(f"Error logging response: {str(e)}")
            self.session.rollback()

    async def log_error(
            self,
            session_id: str,
            error: str,
            metadata: Optional[Dict[str, Any]] = None
    ):
        """Log error"""
        try:
            log_entry = ChatLog(
                session_id=session_id,
                user_id="system",
                log_type="error",
                content=error,
                log_metadata=json.dumps(metadata or {}),
                timestamp=datetime.utcnow()
            )

            self.session.add(log_entry)
            self.session.commit()

            # File logging
            self.logger.error(
                f"Error - Session: {session_id}, Error: {error}"
            )

        except Exception as e:
            self.logger.error(f"Error logging error: {str(e)}")
            self.session.rollback()

    def get_session_logs(
            self,
            session_id: str,
            limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Retrieve logs for a specific session"""
        try:
            logs = self.session.query(ChatLog) \
                .filter(ChatLog.session_id == session_id) \
                .order_by(ChatLog.timestamp.desc()) \
                .limit(limit) \
                .all()

            return [
                {
                    "id": str(log.id),
                    "timestamp": log.timestamp.isoformat(),
                    "log_type": log.log_type,
                    "content": log.content,
                    "metadata": json.loads(log.log_metadata) if log.log_metadata else {},
                    "response_time": log.response_time,
                    "tokens_used": log.tokens_used
                }
                for log in logs
            ]

        except Exception as e:
            self.logger.error(f"Error retrieving session logs: {str(e)}")
            return []

    def get_analytics(
            self,
            start_date: Optional[datetime] = None,
            end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get usage analytics"""
        try:
            query = self.session.query(ChatLog)

            if start_date:
                query = query.filter(ChatLog.timestamp >= start_date)
            if end_date:
                query = query.filter(ChatLog.timestamp <= end_date)

            logs = query.all()

            # Calculate metrics
            total_requests = len([log for log in logs if log.log_type == "request"])
            total_responses = len([log for log in logs if log.log_type == "response"])
            total_errors = len([log for log in logs if log.log_type == "error"])

            avg_response_time = sum(
                log.response_time for log in logs
                if log.response_time and log.log_type == "response"
            ) / max(total_responses, 1)

            total_tokens = sum(
                log.tokens_used for log in logs
                if log.tokens_used and log.log_type == "response"
            )

            unique_sessions = len(set(log.session_id for log in logs))
            unique_users = len(set(log.user_id for log in logs if log.user_id != "system"))

            return {
                "total_requests": total_requests,
                "total_responses": total_responses,
                "total_errors": total_errors,
                "error_rate": total_errors / max(total_requests, 1),
                "avg_response_time": avg_response_time,
                "total_tokens_used": total_tokens,
                "unique_sessions": unique_sessions,
                "unique_users": unique_users
            }

        except Exception as e:
            self.logger.error(f"Error calculating analytics: {str(e)}")
            return {}