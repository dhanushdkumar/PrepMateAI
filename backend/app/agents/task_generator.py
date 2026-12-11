"""Task Generator: normalizes and validates actionable tasks inside generated roadmaps."""

from app.schemas.planning import GeneratedTask, LearningPhase, PreparationRoadmap


class TaskGenerator:
    """Ensures every generated roadmap task has deterministic IDs and valid defaults."""

    def normalize_roadmap_tasks(self, roadmap: PreparationRoadmap) -> PreparationRoadmap:
        """Assign sequential task IDs and sanitize fields across all roadmap phases."""
        task_counter = 1
        normalized_phases: list[LearningPhase] = []

        for phase_idx, phase in enumerate(roadmap.phases, start=1):
            normalized_tasks: list[GeneratedTask] = []
            for task in phase.daily_tasks:
                normalized_tasks.append(
                    GeneratedTask(
                        task_id=f"task-{task_counter}",
                        title=task.title.strip(),
                        subject=task.subject.strip(),
                        description=task.description.strip(),
                        estimated_duration_minutes=task.estimated_duration_minutes,
                        priority=task.priority,
                        difficulty=task.difficulty,
                        completion_status="pending",
                    )
                )
                task_counter += 1

            normalized_phases.append(
                LearningPhase(
                    phase_number=phase_idx,
                    phase_title=phase.phase_title.strip(),
                    subjects=[s.strip() for s in phase.subjects if s.strip()],
                    topics=[t.strip() for t in phase.topics if t.strip()],
                    learning_objectives=[o.strip() for o in phase.learning_objectives if o.strip()],
                    estimated_weeks=phase.estimated_weeks,
                    daily_tasks=normalized_tasks,
                )
            )

        return PreparationRoadmap(
            roadmap_title=roadmap.roadmap_title.strip(),
            target_role=roadmap.target_role.strip(),
            skill_level=roadmap.skill_level.strip(),
            daily_study_hours=roadmap.daily_study_hours,
            target_date=roadmap.target_date,
            summary=roadmap.summary.strip(),
            phases=normalized_phases,
        )
