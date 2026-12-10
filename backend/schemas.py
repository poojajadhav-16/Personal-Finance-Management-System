"""
Pydantic request and response schemas for the Personal Finance Management System API.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=100)
    monthly_income: float = Field(default=45000.0, ge=0)


class LoginRequest(BaseModel):
    email: str
    password: str


class PredictCategoryRequest(BaseModel):
    description: str


class TransactionCreate(BaseModel):
    amount: float = Field(..., gt=0)
    txn_type: Literal["Income", "Expense"] = "Expense"
    description: str = Field(..., min_length=2, max_length=255)
    txn_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    category_id: Optional[int] = None


class GoalCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=100)
    target_amount: float = Field(..., gt=0)
    current_saved: float = Field(default=0.0, ge=0)
    deadline: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    expected_return_rate: float = Field(default=8.0, ge=0, le=50)


class GoalSimulateRequest(BaseModel):
    target_amount: float = Field(..., gt=0)
    current_saved: float = Field(default=0.0, ge=0)
    years: float = Field(default=3.0, gt=0, le=50)
    annual_return_rate: float = Field(default=12.0, ge=0, le=50)
    lump_sum: Optional[float] = Field(default=None, ge=0)
    monthly_sip: Optional[float] = Field(default=None, ge=0)
