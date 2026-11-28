import unittest

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from database.base import Base
from schemas.candidates import (
    CandidateCreate,
    CandidateStatus,
    CandidateUpdate,
    PipelineStage,
)
from services import candidates


class CandidateServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_create_search_assign_and_update_status(self) -> None:
        candidate = candidates.create_candidate(
            self.session,
            CandidateCreate(
                first_name="Ada",
                last_name="Lovelace",
                email="ADA@example.com",
            ),
        )
        candidates.assign_recruiter(self.session, candidate, "recruiter-1")
        candidates.update_candidate_status(
            self.session, candidate, CandidateStatus.ACTIVE
        )

        found = candidates.list_candidates(
            self.session,
            query="ada@EXAMPLE",
            recruiter_id="recruiter-1",
            status=CandidateStatus.ACTIVE,
        )

        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].email, "ada@example.com")
        self.assertEqual(found[0].stage, PipelineStage.SOURCING)
        self.assertEqual(len(found[0].pipeline_history), 1)

    def test_stage_moves_are_recorded_and_repeated_stage_is_ignored(self) -> None:
        candidate = candidates.create_candidate(
            self.session,
            CandidateCreate(
                first_name="Grace",
                last_name="Hopper",
                email="grace@example.com",
            ),
        )

        candidates.update_stage(self.session, candidate, PipelineStage.SCREENING)
        candidates.update_stage(self.session, candidate, PipelineStage.SCREENING)

        history = candidates.get_pipeline_history(self.session, candidate.id)
        self.assertEqual(len(history), 2)
        self.assertIsNone(history[0].from_stage)
        self.assertEqual(history[0].to_stage, PipelineStage.SOURCING)
        self.assertEqual(history[1].from_stage, PipelineStage.SOURCING)
        self.assertEqual(history[1].to_stage, PipelineStage.SCREENING)

    def test_update_changes_candidate_fields(self) -> None:
        candidate = candidates.create_candidate(
            self.session,
            CandidateCreate(
                first_name="Katherine",
                last_name="Johnson",
                email="katherine@example.com",
            ),
        )

        updated = candidates.update_candidate(
            self.session,
            candidate,
            CandidateUpdate(email="KJ@example.com", source="Referral"),
        )

        self.assertEqual(updated.email, "kj@example.com")
        self.assertEqual(updated.source, "Referral")

    def test_candidate_update_rejects_null_required_fields(self) -> None:
        with self.assertRaises(ValidationError):
            CandidateUpdate(email=None)


if __name__ == "__main__":
    unittest.main()
