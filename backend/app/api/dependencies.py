from pathlib import Path
from typing import Annotated

from fastapi import Depends, Request


async def database_path(request: Request) -> Path:
    return request.app.state.database_path


DatabasePath = Annotated[Path, Depends(database_path)]
