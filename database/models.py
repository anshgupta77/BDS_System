from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import uuid
from enum import Enum
from database.base import Base


class CustomerStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class UserRole(str, Enum):
    PRIMARY_SPOC = "primary_spoc"
    SECONDARY_SPOC = "secondary_spoc"
    USER = "user"
    ADMIN = "admin"


class Customer(Base):
    __tablename__ = "customers"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(
        PostgresUUID(as_uuid=True),
        unique=True,
        default=uuid.uuid4,
        nullable=False,
        index=True,
    )
    company_name = Column(String(255), nullable=False)
    website = Column(String(255))
    primary_spoc_name = Column(String(255), nullable=False)
    primary_spoc_title = Column(String(255))
    registered_email = Column(String(255), unique=True, nullable=False, index=True)
    phone_number = Column(String(20))
    number_of_users = Column(Integer, default=1)
    status = Column(String(20), default=CustomerStatus.ACTIVE)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # users = relationship(
    #     "User", back_populates="customer", cascade="all, delete-orphan"
    # )
    # pdf_documents = relationship(
    #     "PDFDocument", back_populates="customer", cascade="all, delete-orphan"
    # )


# class User(Base):
#     __tablename__ = "User"

#     id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
#     tenant_id = Column(
#         PostgresUUID(as_uuid=True),
#         ForeignKey("customers.tenant_id"),
#         nullable=False,
#         index=True,
#     )
#     spoc_name = Column(String(255), nullable=False)
#     spoc_title = Column(String(255))
#     user_email = Column(String(255), unique=True, nullable=False, index=True)
#     phone_number = Column(String(20))
#     is_primary_spoc = Column(Boolean, default=False)
#     role = Column(String(50), default=UserRole.USER)
#     hashed_password = Column(String(255))
#     is_active = Column(Boolean, default=True)
#     last_login = Column(DateTime)
#     created_at = Column(DateTime, default=datetime.utcnow)
#     updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

#     # customer = relationship("Customer", back_populates="users")
#     # chat_sessions = relationship(
#     #     "ChatSession", back_populates="user", cascade="all, delete-orphan"
#     # )


class User(Base):
    __tablename__ = "User"
    __table_args__ = {'schema': 'dbo'}  # Because your table is in the [dbo] schema

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String)
    user_full_name = Column(String)
    user_email = Column(String, unique=True, index=True)
    password = Column(String)
    email_sent = Column(Boolean)
    email_id_verified = Column(Boolean)
    user_role = Column(String)
    active_inactive = Column(Boolean)
    user_designation = Column(String)
    user_picture_name = Column(String)
    user_picture_path = Column(String)
    user_department = Column(String)
    user_country_code = Column(String)
    user_phone_number = Column(String)
    user_address = Column(String)
    user_state = Column(String)
    user_pincode = Column(String)
    auto_datetimestamp_create = Column(DateTime)
    auto_datetimestamp_modify = Column(DateTime)
    auto_datetimestamp_delete = Column(DateTime)
    userID_create = Column(Integer)
    userID_modify = Column(Integer)
    userID_delete = Column(Integer)


class OTP(Base):
    __tablename__ = "otps"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True)
    otp = Column(String)
    expires_at = Column(DateTime)

    def is_expired(self):
        return datetime.utcnow() > self.expires_at


class PDFDocument(Base):
    __tablename__ = "pdf_documents"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("customers.tenant_id"),
        nullable=False,
        index=True,
    )
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255))
    file_size = Column(Integer)
    file_hash = Column(String(64))  # SHA-256 hash
    upload_path = Column(Text)
    processing_status = Column(String(50), default="pending")
    extracted_text = Column(Text)
    extracted_images_count = Column(Integer, default=0)
    extracted_tables_count = Column(Integer, default=0)
    pinecone_index_name = Column(String(255))
    embedding_status = Column(String(50), default="pending")
    uploaded_by = Column(PostgresUUID(as_uuid=True), ForeignKey("User.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # customer = relationship("Customer", back_populates="pdf_documents")
    # chat_sessions = relationship(
    #     "ChatSession", back_populates="pdf_document", cascade="all, delete-orphan"
    # )


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("customers.tenant_id"),
        nullable=False,
        index=True,
    )
    user_id = Column(PostgresUUID(as_uuid=True), ForeignKey("User.id"), nullable=False)
    pdf_document_id = Column(PostgresUUID(as_uuid=True), ForeignKey("pdf_documents.id"))
    session_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # user = relationship("User", back_populates="chat_sessions")
    # pdf_document = relationship("PDFDocument", back_populates="chat_sessions")
    # messages = relationship(
    #     "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    # )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(PostgresUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        PostgresUUID(as_uuid=True), ForeignKey("chat_sessions.id"), nullable=False
    )
    message_type = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    message_metadata = Column(Text)  # JSON string for additional data
    created_at = Column(DateTime, default=datetime.utcnow)

    # session = relationship("ChatSession", back_populates="messages")
