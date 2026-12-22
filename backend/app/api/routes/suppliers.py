from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import Supplier
from app.schemas.supplier import SupplierCreate, SupplierOut

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


@router.post("", response_model=SupplierOut, status_code=201)
def create_supplier(body: SupplierCreate, db: Session = Depends(get_db)):
    if body.tax_id and db.scalar(select(Supplier).where(Supplier.tax_id == body.tax_id)):
        raise HTTPException(409, "Já existe fornecedor com este CNPJ")
    supplier = Supplier(name=body.name, tax_id=body.tax_id)
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


@router.get("", response_model=list[SupplierOut])
def list_suppliers(
    is_active: bool | None = Query(default=None),
    search: str | None = None,
    db: Session = Depends(get_db),
):
    q = select(Supplier).order_by(Supplier.name)
    if is_active is not None:
        q = q.where(Supplier.is_active.is_(is_active))
    if search:
        q = q.where(Supplier.name.ilike(f"%{search.strip()}%"))
    return db.scalars(q).all()


@router.get("/{supplier_id}", response_model=SupplierOut)
def get_supplier(supplier_id: int, db: Session = Depends(get_db)):
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise HTTPException(404, "Fornecedor não encontrado")
    return supplier
