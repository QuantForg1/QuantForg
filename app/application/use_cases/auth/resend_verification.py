"""Resend signup verification email / OTP."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.application.dto.audit import RecordAuditEventCommand
from app.application.dto.auth import MessageDTO, ResendVerificationCommand
from app.application.use_cases.record_audit_event import RecordAuditEventUseCase
from app.domain.enums.audit import AuditAction, AuditOutcome
from app.domain.interfaces.auth import AuthProviderPort

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ResendVerificationUseCase:
    auth: AuthProviderPort
    audit: RecordAuditEventUseCase

    async def execute(self, command: ResendVerificationCommand) -> MessageDTO:
        await self.auth.resend_signup_email(email=command.email)
        try:
            await self.audit.execute(
                RecordAuditEventCommand(
                    action=AuditAction.UPDATE,
                    outcome=AuditOutcome.SUCCESS,
                    resource_type="auth",
                    message="Signup verification resent",
                    ip_address=command.ip_address,
                    user_agent=command.user_agent,
                    metadata={"email": command.email},
                )
            )
        except Exception:
            # Resending a verification code must not fail due to audit storage.
            logger.exception("resend_verification_audit_failed")
        return MessageDTO(
            message=("If an account needs verification, a new code has been sent.")
        )
