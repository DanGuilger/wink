"""Prints the API schema, from which the front end generates its types."""

import json

from wink.app import create_app

if __name__ == "__main__":
    print(json.dumps(create_app().openapi(), indent=2))
