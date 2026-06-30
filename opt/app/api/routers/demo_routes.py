from fastapi import APIRouter
import random

from app.api.clients import get_backend_random_number

demo_router = APIRouter(tags=["demo"])


@demo_router.get("/random-number")
async def get_random_number():
    # Example API endpoint for returning a random number
    rand_int = random.randint(1, 100)
    print("sending: " + str(rand_int))
    return {"randomNumber": rand_int}


@demo_router.get("/tunnel/random-number")
async def get_tunnel_random_number():
    # call the backend for a random number

    rand_int = await get_backend_random_number()

    print("forwarding: " + str(rand_int))
    return {"randomNumber": rand_int}
