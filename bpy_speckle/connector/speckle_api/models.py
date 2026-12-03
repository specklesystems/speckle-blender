"""Model queries and creation."""

from typing import List, Optional, Tuple

from specklepy.api.inputs import CreateModelInput
from specklepy.api.inputs.project_inputs import ProjectModelsFilter
from specklepy.api.models.current import Model
from specklepy.logging.exceptions import GraphQLException

from ..utils.misc import format_relative_time
from .client_cache import api_read, client_cache


@api_read("fetching models", list)
def get_models_for_project(
    account_id: str, project_id: str, search: Optional[str] = None
) -> List[Tuple[str, str, str]]:
    """
    fetches models for a given project from the Speckle server
    """
    if not account_id or not project_id:
        print(
            f"Error: Invalid inputs - account_id: {account_id}, project_id: {project_id}"
        )
        return []

    # Get cached client
    client = client_cache.get_client(account_id)
    if not client:
        print(f"Error: Could not get client for account: {account_id}")
        return []

    try:
        client.project.get(project_id)
    except Exception as e:
        print(f"Error: Project with ID {project_id} not found: {str(e)}")
        return []

    filter = ProjectModelsFilter(search=search) if search else None

    models: List[Model] = client.model.get_models(
        project_id=project_id, models_limit=10, models_filter=filter
    ).items

    return [
        (
            model.name,
            model.id,
            format_relative_time(model.updated_at),
        )
        for model in models
    ]


def _rejected_by_schema(error: GraphQLException) -> bool:
    return any(
        isinstance(item, dict)
        and (item.get("extensions") or {}).get("code") == "GRAPHQL_VALIDATION_FAILED"
        for item in error.errors or []
    )


def create_model(account_id: str, project_id: str, model_name: str) -> Tuple[str, str]:
    try:
        # Get cached client
        client = client_cache.get_client(account_id)
        if not client:
            raise ValueError(f"Could not get client for account: {account_id}")

        try:
            model = client.model.create(
                input=CreateModelInput(
                    name=model_name, description="", project_id=project_id
                )
            )
        except GraphQLException as error:
            if not _rejected_by_schema(error):
                raise
            # modelMutations.create stays the first call so a server that has
            # it is asked exactly as before. A server without it rejects the
            # request at validation, before anything runs, so the second call
            # cannot leave two models behind. The input is imported here
            # because a specklepy older than the method does not have it, and
            # an import at the top would then break every server (ENG-12018).
            from specklepy.api.inputs.model_inputs import DocumentCreateModelInput

            model = client.model.create_document_model(
                DocumentCreateModelInput(name=model_name, project_id=project_id)
            )
        return (model.id, model.name)
    except Exception as e:
        # Clear cache on error to prevent stale clients
        client_cache.clear()
        raise e
