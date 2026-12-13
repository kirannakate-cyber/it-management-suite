"""
Security background tasks
सिक्युरिटी बॅकग्राउंड टास्क्स
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
import asyncio
import random

from app.core.database import AsyncSessionLocal
from app.models.computer import Computer
from app.models.security import SecurityScan, ScanStatus, Vulnerability, VulnerabilitySeverity, ComplianceCheck, ComplianceStatus
from app.core.celery_app import celery_app


@shared_task
def run_scheduled_scans():
    """Run scheduled security scans"""
    async def _scan():
        async with AsyncSessionLocal() as db:
            # Get pending scans
            result = await db.execute(
                select(SecurityScan).where(SecurityScan.status == ScanStatus.PENDING)
            )
            scans = result.scalars().all()

            for scan in scans:
                try:
                    await execute_security_scan(scan.id, db)
                except Exception as e:
                    print(f"Error running scan {scan.id}: {e}")

    asyncio.run(_scan())


async def execute_security_scan(scan_id: str, db: AsyncSession):
    """Execute a security scan"""
    result = await db.execute(
        select(SecurityScan).where(SecurityScan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if not scan:
        return

    scan.status = ScanStatus.RUNNING
    scan.started_at = datetime.utcnow()
    await db.commit()

    # Simulate scan
    await asyncio.sleep(3)

    # Generate random vulnerabilities
    threats_found = random.randint(0, 5)
    threats_resolved = 0

    if threats_found > 0:
        for _ in range(threats_found):
            vuln = Vulnerability(
                computer_id=scan.computer_id,
                cve_id=f"CVE-2024-{random.randint(1000, 9999)}",
                title=f"Vulnerability in {random.choice(['Windows', 'Chrome', 'Office', 'Adobe'])}",
                severity=random.choice(list(VulnerabilitySeverity)),
                cvss_score=round(random.uniform(4.0, 9.8), 1),
                affected_software=random.choice(['Windows', 'Chrome', 'Office', 'Adobe Reader']),
                affected_version=f"{random.randint(1, 20)}.{random.randint(0, 9)}",
                published_date=datetime.utcnow() - timedelta(days=random.randint(1, 365)),
                remediation="Apply latest security updates",
            )
            db.add(vuln)

    scan.status = ScanStatus.COMPLETED
    scan.completed_at = datetime.utcnow()
    scan.threats_found = threats_found
    scan.threats_resolved = threats_resolved
    scan.scan_duration_seconds = int((scan.completed_at - scan.started_at).total_seconds())
    await db.commit()


@shared_task
def check_all_compliance():
    """Check compliance for all computers"""
    async def _check():
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Computer.id))
            computer_ids = [r[0] for r in result.all()]

            for computer_id in computer_ids:
                try:
                    await check_computer_compliance(computer_id, db)
                except Exception as e:
                    print(f"Error checking compliance for {computer_id}: {e}")

    asyncio.run(_check())


async def check_computer_compliance(computer_id: str, db: AsyncSession):
    """Check compliance for a single computer"""
    categories = [
        "bitlocker", "tpm", "firewall", "updates", "usb", "admin", "antivirus", "encryption"
    ]

    for category in categories:
        # Simulate compliance check
        status = random.choice(list(ComplianceStatus))
        compliant = status == ComplianceStatus.COMPLIANT

        check = ComplianceCheck(
            computer_id=computer_id,
            check_name=f"{category}_check",
            category=category,
            status=status,
            expected_value="Enabled/Compliant",
            actual_value="Enabled" if compliant else "Disabled/Non-compliant",
            remediation=f"Enable {category}" if not compliant else None,
            severity=VulnerabilitySeverity.MEDIUM if not compliant else VulnerabilitySeverity.INFO,
            checked_at=datetime.utcnow(),
        )
        db.add(check)

    await db.commit()