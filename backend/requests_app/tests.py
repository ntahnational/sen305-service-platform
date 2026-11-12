from django.test import TestCase

# Create your tests here.
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from django.test import TestCase
from requests_app.models import Category, ServiceRequest


py_user_model = get_user_model()


class ServiceRequestAssignmentTests(TestCase):

    def setUp(self):
        self.requester = py_user_model.objects.create_user(username="test_requester")
        self.category = Category.objects.create(name="Hardware Support")

    def test_resolved_request_requires_summary_and_timestamp(self):
        # A resolved or closed request without resolution_summary or resolved_at must fail full_clean()
        req = ServiceRequest(
            requester=self.requester,
            category=self.category,
            title="Broken Monitor",
            description="Display does not turn on.",
            location="Lab 1",
            priority=2,
            status=ServiceRequest.Status.RESOLVED,
            resolved_at=None,
            resolution_summary=""
        )
        with self.assertRaises(ValidationError) as ctx:
            req.full_clean()
        
        self.assertIn("resolved_at", ctx.exception.error_dict)
        self.assertIn("resolution_summary", ctx.exception.error_dict)

    def test_valid_resolved_request_passes(self):
        # A resolved request with valid timestamp and summary should pass validation
        req = ServiceRequest(
            requester=self.requester,
            category=self.category,
            title="Working Monitor",
            description="Display fixed.",
            location="Lab 1",
            priority=2,
            status=ServiceRequest.Status.RESOLVED,
            resolved_at=timezone.now(),
            resolution_summary="Replaced the power cable successfully."
        )
        try:
            req.full_clean()
        except ValidationError:
            self.fail("full_clean() raised ValidationError unexpectedly for valid resolved request.")

    def test_due_date_filtering(self):
        # Test creating requests with different due dates and querying those due before a chosen time
        future_time = timezone.now() + timedelta(days=5)
        past_time = timezone.now() - timedelta(days=1)

        req1 = ServiceRequest.objects.create(
            requester=self.requester,
            category=self.category,
            title="Future Due Request",
            description="Due in 5 days.",
            location="Lab 2",
            priority=3,
            due_at=future_time
        )
        req2 = ServiceRequest.objects.create(
            requester=self.requester,
            category=self.category,
            title="Past Due Request",
            description="Due yesterday.",
            location="Lab 2",
            priority=3,
            due_at=past_time
        )

        cutoff = timezone.now() + timedelta(days=2)
        due_soon = ServiceRequest.objects.filter(due_at__lt=cutoff)
        
        self.assertIn(req2, due_soon)
        self.assertNotIn(req1, due_soon)