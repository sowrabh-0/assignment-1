from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "infrastructure.yml"


def load_workflow():
    return yaml.load(WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def test_pull_requests_run_plan_only():
    workflow = load_workflow()
    assert "pull_request" in workflow["on"]
    assert "plan" in workflow["jobs"]
    assert "pull_request" in workflow["jobs"]["plan"]["if"]
    assert "pull_request" not in workflow["jobs"]["apply"]["if"]
    assert "pull_request" not in workflow["jobs"]["destroy-plan"]["if"]


def test_manual_actions_cover_plan_apply_and_destroy():
    workflow = load_workflow()
    options = workflow["on"]["workflow_dispatch"]["inputs"]["action"]["options"]
    assert options == ["plan", "apply", "destroy"]


def test_apply_uses_downloaded_saved_plan_without_replanning():
    workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")
    apply_job = workflow_text.split("\n  apply:", maxsplit=1)[1].split(
        "\n  destroy-plan:", maxsplit=1
    )[0]

    assert "actions/download-artifact@v4" in apply_job
    assert "terraform apply -auto-approve tfplan" in apply_job
    assert "terraform plan" not in apply_job
    assert "aws cloudfront create-invalidation" in apply_job
    assert "cloudfront_distribution_id" in apply_job


def test_plan_artifact_contains_binary_and_readable_output():
    workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "terraform/tfplan" in workflow_text
    assert "terraform/plan.txt" in workflow_text
    assert "terraform/build/query-lambda.zip" in workflow_text
    assert "terraform/build/ingestion-lambda.zip" in workflow_text
    assert "Publish plan in pull request" in workflow_text
