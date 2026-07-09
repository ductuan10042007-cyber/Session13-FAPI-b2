from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from b2.database import Base, engine, get_db
from b2.models import BoardingSlot
from schemas import (
    BoardingSlotCreate,
    BoardingSlotUpdate,
    BoardingSlotResponse,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pet Boarding Slots API")


def api_response(request, status_code, message, error, data):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": request.url.path,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=api_response(
            request,
            exc.status_code,
            exc.detail,
            "Not Found" if exc.status_code == 404 else "Bad Request",
            None
        )
    )


@app.post("/boarding-slots")
def create_slot(
    slot: BoardingSlotCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        exist = db.query(BoardingSlot).filter(
            BoardingSlot.slot_number == slot.slot_number
        ).first()

        if exist:
            raise HTTPException(
                status_code=400,
                detail="Slot number already exists"
            )

        new_slot = BoardingSlot(**slot.model_dump())

        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)

        return api_response(
            request,
            201,
            "Thêm khoang lưu trú thành công",
            None,
            BoardingSlotResponse.model_validate(new_slot).model_dump()
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Internal Server Error"
        )


@app.get("/boarding-slots")
def get_all_slots(
    request: Request,
    db: Session = Depends(get_db)
):
    slots = db.query(BoardingSlot).all()

    return api_response(
        request,
        200,
        "Lấy danh sách thành công",
        None,
        [
            BoardingSlotResponse.model_validate(i).model_dump()
            for i in slots
        ]
    )


@app.get("/boarding-slots/{slot_id}")
def get_slot(
    slot_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    slot = db.query(BoardingSlot).filter(
        BoardingSlot.id == slot_id
    ).first()

    if not slot:
        raise HTTPException(
            status_code=404,
            detail="Boarding slot not found"
        )

    return api_response(
        request,
        200,
        "Lấy thông tin thành công",
        None,
        BoardingSlotResponse.model_validate(slot).model_dump()
    )


@app.put("/boarding-slots/{slot_id}")
def update_slot(
    slot_id: int,
    slot: BoardingSlotUpdate,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        old_slot = db.query(BoardingSlot).filter(
            BoardingSlot.id == slot_id
        ).first()

        if not old_slot:
            raise HTTPException(
                status_code=404,
                detail="Boarding slot not found"
            )

        data = slot.model_dump(exclude_unset=True)

        if "slot_number" in data:
            duplicate = db.query(BoardingSlot).filter(
                BoardingSlot.slot_number == data["slot_number"],
                BoardingSlot.id != slot_id
            ).first()

            if duplicate:
                raise HTTPException(
                    status_code=400,
                    detail="Slot number already exists"
                )

        for key, value in data.items():
            setattr(old_slot, key, value)

        db.commit()
        db.refresh(old_slot)

        return api_response(
            request,
            200,
            "Cập nhật khoang lưu trú thành công",
            None,
            BoardingSlotResponse.model_validate(old_slot).model_dump()
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Internal Server Error"
        )


@app.delete("/boarding-slots/{slot_id}")
def delete_slot(
    slot_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    try:
        slot = db.query(BoardingSlot).filter(
            BoardingSlot.id == slot_id
        ).first()

        if not slot:
            raise HTTPException(
                status_code=404,
                detail="Boarding slot not found"
            )

        db.delete(slot)
        db.commit()

        return api_response(
            request,
            200,
            "Xóa khoang lưu trú thành công",
            None,
            None
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Internal Server Error"
        )