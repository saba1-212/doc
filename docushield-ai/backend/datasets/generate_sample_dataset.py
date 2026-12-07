"""Generate the synthetic demonstration dataset (390 rows, 130 per risk class).

The records are assembled from hand-written clause templates. They are meant
for demonstration only and are NOT representative of real compliance documents.

Usage:  python datasets/generate_sample_dataset.py
"""
import csv
import os
import random

SEED = 42
PER_CLASS = 130
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_documents.csv")

CATEGORIES = [
    "Terms of Service", "Non-Disclosure Agreement", "Employment Contract",
    "Privacy Policy", "Data Processing Agreement", "Vendor Agreement",
]

PARTIES = ["the Company", "the Provider", "the Vendor", "the Employer", "the Service", "the Processor"]
COUNTERPARTIES = ["the Customer", "the Client", "the User", "the Employee", "the Recipient", "the Controller"]

OPENERS = {
    "Terms of Service": "These Terms of Service govern access to and use of the platform provided by {p}.",
    "Non-Disclosure Agreement": "This Non-Disclosure Agreement is entered into between {p} and {c} to protect confidential information.",
    "Employment Contract": "This Employment Contract sets out the terms of employment between {p} and {c}.",
    "Privacy Policy": "This Privacy Policy explains how {p} collects, uses and protects personal information.",
    "Data Processing Agreement": "This Data Processing Agreement governs the processing of personal data by {p} on behalf of {c}.",
    "Vendor Agreement": "This Vendor Agreement describes the supply of goods and services by {p} to {c}.",
}

LOW = [
    "{p} collects only the minimum personal data necessary to provide the service.",
    "Personal information is never sold, rented or shared with third parties for marketing.",
    "{c} may request access to, correction of or deletion of their data at any time free of charge.",
    "Either party may terminate this agreement with thirty days written notice without penalty.",
    "All data is encrypted in transit and at rest using industry standard security controls.",
    "Confidential information will be returned or securely destroyed at the end of the agreement.",
    "{p} will notify {c} of any material change to these terms at least thirty days in advance.",
    "Data is stored within the European Union and is not transferred outside the region.",
    "The employee is entitled to paid annual leave, sick leave and statutory benefits.",
    "Payment is due within thirty days of a valid invoice and no hidden fees apply.",
    "{c} retains full ownership of all content and data they provide.",
    "Records are retained only for as long as required by law and then deleted.",
    "Cookies are used solely for essential site functionality and can be disabled by the user.",
    "Each party remains responsible for its own obligations under applicable law.",
    "Disputes will first be resolved through good faith negotiation and mediation.",
    "{p} maintains appropriate insurance and accepts liability for its own negligence.",
    "Any subprocessor requires prior written approval from {c}.",
    "Confidentiality obligations are mutual and limited to clearly marked information.",
    "Working hours are forty hours per week with overtime compensated at the agreed rate.",
    "The service level target is 99.9 percent availability with service credits for downtime.",
]

MEDIUM = [
    "{p} may share aggregated or de-identified data with selected business partners.",
    "This agreement renews automatically for successive one year terms unless cancelled sixty days before renewal.",
    "{p} may update these terms from time to time and continued use constitutes acceptance.",
    "Liability of {p} is limited to the fees paid in the twelve months preceding the claim.",
    "{p} may engage subcontractors to perform part of the services with notice to {c}.",
    "Personal data may be transferred to service providers located in other countries under standard contractual clauses.",
    "Usage analytics and cookies are used to improve the service and measure performance.",
    "The employee agrees to a non-compete restriction of six months within the same region.",
    "Data may be retained for up to five years for business and legal purposes.",
    "{p} may suspend the service for non-payment after providing notice.",
    "Confidentiality obligations survive for three years after termination.",
    "Late payments accrue interest at one and a half percent per month.",
    "Either party may terminate for convenience with ninety days notice subject to an early termination fee.",
    "Security incidents will be reported to {c} within seventy two hours of discovery.",
    "{p} may use customer feedback to improve its products without compensation.",
    "Disputes are subject to binding arbitration in the jurisdiction of {p}.",
    "The employee may be required to work additional hours during peak periods.",
    "Prices may be adjusted annually in line with inflation upon written notice.",
    "Marketing emails are sent by default and {c} may opt out at any time.",
    "Audit rights are limited to one audit per year at the expense of {c}.",
]

HIGH = [
    "{p} may sell personal data to third parties including advertisers and data brokers without further consent.",
    "{p} shall have no liability whatsoever for any damages, losses or data breaches however caused.",
    "{c} waives all rights to bring any claim or participate in any class action against {p}.",
    "{p} may change these terms at any time without notice and at its sole discretion.",
    "Sensitive personal data including health records, biometric data and social security numbers is collected and shared.",
    "Data may be transferred to any country worldwide without safeguards or additional protection.",
    "{p} may appoint subcontractors and subprocessors at its sole discretion without notice or approval.",
    "All intellectual property created by {c}, including work outside working hours, is irrevocably assigned to {p}.",
    "The agreement renews automatically and cannot be cancelled before the end of a five year minimum term.",
    "Location, browsing history and contacts are tracked across third party sites for targeted advertising.",
    "{c} must indemnify {p} against all claims, including claims caused by the negligence of {p}.",
    "{p} may retain personal data indefinitely, including after account deletion.",
    "Security incidents will be disclosed only at the discretion of {p}, with no obligation to notify.",
    "The employee may be terminated immediately without cause, notice or severance pay.",
    "Children's personal information may be collected without verified parental consent.",
    "{p} may access, read and monitor all private communications and files of {c}.",
    "A non-compete restriction applies worldwide for five years after termination.",
    "Fees may be increased at any time without notice and are non-refundable.",
    "Confidential information of {c} may be disclosed to affiliates and partners without restriction.",
    "{p} disclaims all warranties and accepts no responsibility for regulatory non-compliance.",
]

POOLS = {"Low": LOW, "Medium": MEDIUM, "High": HIGH}
NEUTRAL = [
    "This document is governed by the laws of the applicable jurisdiction.",
    "Headings are for convenience only and do not affect interpretation.",
    "Notices must be given in writing to the addresses listed above.",
    "If any provision is held invalid the remaining provisions remain in effect.",
    "This agreement constitutes the entire agreement between the parties.",
]


def make_record(rng, label):
    cat = rng.choice(CATEGORIES)
    p, c = rng.choice(PARTIES), rng.choice(COUNTERPARTIES)
    pool = POOLS[label]
    clauses = rng.sample(pool, rng.randint(4, 6))
    # A little cross-class noise makes the task less trivial.
    if label == "High" and rng.random() < 0.5:
        clauses.append(rng.choice(MEDIUM))
    if label == "Medium" and rng.random() < 0.4:
        clauses.append(rng.choice(LOW))
    if label == "Low" and rng.random() < 0.2:
        clauses.append(rng.choice(MEDIUM))
    clauses.append(rng.choice(NEUTRAL))
    rng.shuffle(clauses)
    text = " ".join([OPENERS[cat]] + clauses).format(p=p, c=c)
    return {"text": text, "risk_label": label, "category": cat}


def generate(path=OUT, seed=SEED, per_class=PER_CLASS):
    rng = random.Random(seed)
    rows = [make_record(rng, label) for label in ("Low", "Medium", "High") for _ in range(per_class)]
    rng.shuffle(rows)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["text", "risk_label", "category"])
        writer.writeheader()
        writer.writerows(rows)
    return path


if __name__ == "__main__":
    out = generate()
    print(f"Wrote {3 * PER_CLASS} rows to {out}")
