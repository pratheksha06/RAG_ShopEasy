"""Generates and ingests realistic ShopEasy demonstration policy documents (PDF, DOCX, TXT)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Tuple

import pymupdf  # PyMuPDF for generating clean multi-page PDF sample policies
from docx import Document as DocxDocument

from app.routes.documents import ingest_document_bytes
from app.services.vector_store import DuplicateDocumentError, vector_store
from app.utils.config import settings

logger = logging.getLogger("shopeasy.rag.sample_policies")

DEMONSTRATION_BANNER = (
    "DEMONSTRATION POLICY NOTICE: This document is a realistic sample policy created solely "
    "for demonstrating the ShopEasy RAG Customer Support Chatbot. It is not an actual "
    "legally binding company policy."
)

SAMPLE_POLICIES: List[Tuple[str, str, List[Tuple[str, str]]]] = [
    (
        "ShopEasy_Refund_Policy.pdf",
        "pdf",
        [
            (
                "1. Refund Eligibility and Refund Period",
                f"{DEMONSTRATION_BANNER}\n\n"
                "ShopEasy offers a standard 7-calendar-day refund period from the date of product "
                "delivery for eligible items. To qualify for a refund, the item must be unused, "
                "unwashed, in its original packaging with all tags, accessories, manuals, and the "
                "original invoice intact. Refunds are approved only after the returned product "
                "passes our doorstep or warehouse quality inspection.",
            ),
            (
                "2. Refund Processing Timelines by Payment Method",
                "Once a return passes quality inspection or a prepaid order is cancelled before "
                "dispatch, refunds are processed according to the original payment method:\n"
                "- ShopEasy Wallet and UPI payments: 24 to 48 hours.\n"
                "- Credit Cards, Debit Cards, and NetBanking: 5 to 7 business days.\n"
                "- Cash on Delivery (COD) orders: 3 to 5 business days via NEFT bank transfer "
                "or instant ShopEasy Wallet credit as selected by the customer.",
            ),
            (
                "3. Non-Refundable Items and Exceptions",
                "The following categories are non-refundable unless received damaged, defective, "
                "or incorrect: perishable food items, opened personal care and hygiene products, "
                "digital gift cards, downloadable software licenses, and customized or engraved orders. "
                "Original express shipping fees are non-refundable unless the return is due to a "
                "ShopEasy fulfillment error.",
            ),
        ],
    ),
    (
        "ShopEasy_Return_and_Replacement_Policy.docx",
        "docx",
        [
            (
                "1. General Return Window and Conditions",
                f"{DEMONSTRATION_BANNER}\n\n"
                "Customers may initiate a return request within 7 calendar days of delivery through "
                "the 'My Orders' section. Returned items must retain original seals, brand tags, "
                "and manufacturer packaging. Pickups are scheduled within 2 to 3 business days after "
                "return approval.",
            ),
            (
                "2. Damaged, Defective, or Incorrect Products",
                "Yes, you can return a damaged, defective, or wrong product. Customers must report "
                "physical transit damage, missing components, or defective items within 48 hours of "
                "delivery and upload clear unboxing or product photographs in the support portal. "
                "ShopEasy provides free reverse pickup and offers either a full refund or a free "
                "replacement unit based on stock availability.",
            ),
            (
                "3. Replacement Eligibility and Exceptions",
                "Free replacements are limited to one replacement per order item. If a replacement "
                "unit is out of stock, ShopEasy will issue a 100% refund to the original payment "
                "method. Products marked 'Final Sale', innerwear, and opened consumables cannot be "
                "returned or replaced unless damaged on arrival.",
            ),
        ],
    ),
    (
        "ShopEasy_Delivery_and_Shipping_Policy.txt",
        "txt",
        [
            (
                "1. Standard and Express Delivery Timelines",
                f"{DEMONSTRATION_BANNER}\n\n"
                "Orders are typically dispatched within 24 hours of confirmation (excluding Sundays "
                "and public holidays). Delivery timelines depend on your location and shipping tier:\n"
                "- Standard Delivery: 3 to 5 business days for metro cities, and 5 to 7 business days "
                "for non-metro and remote locations.\n"
                "- Express Delivery: 1 to 2 business days in eligible metropolitan pin codes.",
            ),
            (
                "2. Shipping Charges and Free Delivery Threshold",
                "ShopEasy offers free Standard Delivery on all orders totaling Rs. 499 ($25) or more. "
                "Orders below Rs. 499 incur a flat Standard Delivery fee of Rs. 49 ($3). Express "
                "Delivery carries a flat fee of Rs. 99 ($6) per order regardless of order value.",
            ),
            (
                "3. Order Tracking and Failed Delivery Attempts",
                "A live tracking link is sent via SMS and email once your order ships. Our courier "
                "partner makes up to 3 delivery attempts over consecutive business days. If all 3 "
                "attempts fail because the customer is unreachable, the shipment returns to our "
                "fulfillment center and a prepaid refund is initiated within 5 business days.",
            ),
        ],
    ),
    (
        "ShopEasy_Order_Cancellation_Policy.txt",
        "txt",
        [
            (
                "1. Cancelling an Order Before Dispatch",
                f"{DEMONSTRATION_BANNER}\n\n"
                "You can cancel an order free of charge anytime before it is packed or dispatched "
                "by visiting 'My Orders', selecting the order, and clicking 'Cancel Order'. "
                "Instant confirmation is sent via email and SMS.",
            ),
            (
                "2. Cancelling After Shipment and Exceptions",
                "Once an order has been shipped or handed over to the courier, direct cancellation "
                "is no longer available. In that case, you may refuse the package at the time of "
                "delivery or submit a return request after delivery under our Return Policy. "
                "Customized or made-to-order products can only be cancelled within 2 hours of order "
                "placement.",
            ),
            (
                "3. Refunds for Cancelled Prepaid Orders",
                "For cancelled prepaid orders, the full amount is automatically refunded to the "
                "original payment source within 3 to 5 business days (24 to 48 hours for UPI and "
                "ShopEasy Wallet).",
            ),
        ],
    ),
    (
        "ShopEasy_Warranty_Policy.docx",
        "docx",
        [
            (
                "1. Standard Warranty Coverage Period",
                f"{DEMONSTRATION_BANNER}\n\n"
                "All electronics, smart devices, and home appliances sold by ShopEasy carry a "
                "standard 1-year (12-month) limited manufacturer warranty from the invoice date, "
                "unless a longer period is explicitly stated on the product listing. Included "
                "accessories such as chargers, cables, and removable batteries carry a 6-month "
                "limited warranty.",
            ),
            (
                "2. Warranty Exclusions",
                "The ShopEasy warranty covers manufacturing and hardware defects under normal use. "
                "It does not cover accidental drops, physical breakage, liquid or water damage, "
                "power-surge damage, cosmetic wear and tear, or repairs performed by unauthorized "
                "third-party technicians.",
            ),
            (
                "3. How to File a Warranty Claim",
                "To submit a warranty claim, provide your ShopEasy order invoice, product serial "
                "number, and a brief description of the defect in the Support Center. Approved "
                "warranty repairs or replacements are completed within 10 to 14 business days.",
            ),
        ],
    ),
    (
        "ShopEasy_Payment_and_Transaction_Policy.txt",
        "txt",
        [
            (
                "1. Accepted Payment Methods",
                f"{DEMONSTRATION_BANNER}\n\n"
                "ShopEasy accepts Credit Cards, Debit Cards, UPI, NetBanking, ShopEasy Wallet, "
                "and Cash on Delivery (COD). Cash on Delivery is available for eligible pin codes "
                "on orders up to Rs. 10,000 ($150).",
            ),
            (
                "2. Failed Payments and Auto-Reversal Rules",
                "If your payment fails during checkout but the amount is deducted from your bank "
                "account, UPI app, or card, do not place duplicate orders immediately. Failed "
                "transactions are automatically reconciled and reversed by the bank or payment "
                "gateway within 5 to 7 business days (UPI reversals typically complete within "
                "24 to 48 hours). If the amount is not credited after 7 business days, contact "
                "ShopEasy Support with your transaction reference number.",
            ),
            (
                "3. Duplicate Charges and Payment Security",
                "If you were charged twice for a single order, share your order ID and bank UTR "
                "or transaction reference with customer support; verified duplicate charges are "
                "refunded within 5 business days. All transactions use PCI-DSS compliant SSL "
                "encryption. ShopEasy representatives will never ask for your card PIN, CVV, OTP, "
                "or UPI PIN.",
            ),
        ],
    ),
]


def _build_pdf_bytes(sections: List[Tuple[str, str]]) -> bytes:
    doc = pymupdf.open()
    for heading, body in sections:
        page = doc.new_page()
        text = f"{heading}\n\n{body}"
        rect = pymupdf.Rect(50, 50, 545, 790)
        page.insert_textbox(rect, text, fontsize=11, fontname="helv")
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _build_docx_bytes(sections: List[Tuple[str, str]]) -> bytes:
    import io

    doc = DocxDocument()
    for heading, body in sections:
        doc.add_heading(heading, level=1)
        for para in body.split("\n\n"):
            doc.add_paragraph(para)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _build_txt_bytes(sections: List[Tuple[str, str]]) -> bytes:
    blocks = [f"{heading}\n\n{body}" for heading, body in sections]
    return "\n\n".join(blocks).encode("utf-8")


def ensure_sample_policies_loaded() -> Dict[str, int]:
    """Create and ingest the 6 demonstration policy documents if the index is empty."""
    sample_dir = settings.policies_dir / "samples"
    sample_dir.mkdir(parents=True, exist_ok=True)

    # Always write physical sample policy files so users can inspect or re-upload them
    generated_files: List[Tuple[str, bytes]] = []
    for filename, fmt, sections in SAMPLE_POLICIES:
        if fmt == "pdf":
            data = _build_pdf_bytes(sections)
        elif fmt == "docx":
            data = _build_docx_bytes(sections)
        else:
            data = _build_txt_bytes(sections)

        file_path = sample_dir / filename
        if not file_path.exists():
            file_path.write_bytes(data)
        generated_files.append((filename, data))

    if not settings.auto_ingest_sample_policies:
        return {"ingested": 0, "skipped": len(generated_files)}

    if vector_store.total_documents > 0:
        return {"ingested": 0, "skipped": len(generated_files)}

    ingested = 0
    skipped = 0
    for filename, data in generated_files:
        try:
            ingest_document_bytes(
                filename=filename,
                content=data,
                is_sample=True,
                persist_raw_file=False,
            )
            ingested += 1
        except DuplicateDocumentError:
            skipped += 1
        except Exception as exc:
            logger.exception("Failed ingesting sample policy '%s': %s", filename, exc)

    logger.info("Sample policy bootstrap complete: ingested=%d, skipped=%d", ingested, skipped)
    return {"ingested": ingested, "skipped": skipped}
