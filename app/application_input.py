"""Editable synthetic source records. Model rows are derived from these records."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model, field_validator

from loans.core.schema import load_schema


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


Money = Annotated[float, Field(ge=0, le=1e12)]
Month = Annotated[str, Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]
Text = Annotated[str, Field(min_length=1, max_length=160)]


def input_fields(source):
    fields = {}
    for f in load_schema().features:
        if f["source"] != source:
            continue
        if "levels" in f:
            fields[f["name"]] = (Literal[tuple(f["levels"])], ...)
        else:
            number = (
                float
                if f["name"]
                in {
                    "income_regularity",
                    "monthly_income",
                    "loan_amount",
                    "avg_monthly_balance",
                }
                else int
            )
            fields[f["name"]] = (number, Field(ge=f["min"], le=f["max"]))
    return fields


ApplicationFields = create_model(
    "ApplicationFields", __base__=Record, **input_fields("application")
)


class Tradeline(Record):
    tradeline_id: Text
    kind: Literal[
        "gold_loan",
        "personal_loan",
        "consumer_durable",
        "two_wheeler",
        "msme_loan",
        "credit_card",
    ]
    status: Literal["open", "closed"]
    sanctioned: Money | None = None
    outstanding: Money
    emi: Money
    credit_limit: Money | None = None
    dpd_bucket_12m: int = Field(ge=0, le=4)
    late_month: Month | None = None
    opened: Month | None = None
    closed: Month | None = None


class Enquiry(Record):
    date: date
    lender: Text


class Bureau(Record):
    credit_vintage_months: int = Field(ge=0, le=240)
    tradelines: list[Tradeline]
    enquiries: list[Enquiry]

    @field_validator("tradelines")
    @classmethod
    def unique_tradelines(cls, lines):
        ids = [line.tradeline_id for line in lines]
        if len(set(ids)) != len(ids):
            raise ValueError(
                "Each tradeline needs a unique ID to match its payment evidence"
            )
        return lines


class Payment(Record):
    tradeline_id: Text
    month: Month
    amount: Money


class Debit(Payment):
    on_time: bool


class Balance(Record):
    tradeline_id: Text
    month: Month
    closing_balance: Money


class Evidence(Record):
    months_covered: list[Month]
    monthly_credits: list[Money]
    emi_debits: list[Debit]
    loan_closures: list[Payment]
    card_statements: list[Balance]


Statement = create_model("Statement", __base__=Evidence, **input_fields("statement"))


class SourceApplication(Record):
    applicant_id: Text
    synthetic_applicant: Literal[True] = True
    display_name: Text
    gender: Literal["F", "M"]
    as_of: date = Field(ge=date(1901, 1, 1))
    application: ApplicationFields
    bureau: Bureau
    statement: Statement
