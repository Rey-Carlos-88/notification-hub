
from fastapi import APIRouter, HTTPException, status

from app.application.use_cases.notifications import (
    NotificationUseCase,
    DuplicateNotificationEventError,
)

from app.schemas.notification import (
    NotificationDispatchRequest,
    NotificationDispatchResponse,
)


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
)


@router.post(
    "/dispatch",
    response_model=NotificationDispatchResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Dispatch notification",
    description=(
        "Persists a notification and its transactional "
        "outbox message for asynchronous processing."
    ),
    responses={
        409: {
            "description": "Notification event already exists."
        }
    },
)
def dispatch_notification(
    request: NotificationDispatchRequest,
):
    try:
        use_case = NotificationUseCase()

        notification_id = use_case.dispatch(request)

        return NotificationDispatchResponse(
            notification_id=notification_id,
            event_id=request.event_id,
            status="accepted",
            channels=request.channels,
            message=(
                "Notification accepted and persisted "
                "successfully."
            ),
        )

    except DuplicateNotificationEventError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DUPLICATE_EVENT",
                "message": (
                    "A notification with this event_id "
                    "already exists."
                ),
            },
        )
