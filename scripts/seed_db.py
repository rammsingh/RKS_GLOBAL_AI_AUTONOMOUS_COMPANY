"""CLI script to seed 10 human seats, 10 departments, 100 agents, and commercial catalogs."""

import asyncio
from backend.agents.seeder import seed_core_organization
from backend.core.database import get_session_factory


async def main() -> None:
    factory = get_session_factory()
    async with factory() as db:
        result = await seed_core_organization(db)
        print("Database seeded:", result)


if __name__ == "__main__":
    asyncio.run(main())
