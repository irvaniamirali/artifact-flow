import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from src.provisioner.client import NexusError
from src.provisioner.config import Config
from src.provisioner.repositories import apt, docker, helm, npm, pypi
from src.provisioner.provisioner import (
    docker_proxy_request_schema,
    docker_update_payload,
    ensure_anonymous_docker_pulls,
    find_drift,
    provision,
    validate_configuration,
    verify_anonymous_docker_pulls,
)


DOCKER_REQUEST_SCHEMA = {
    "type": "object",
    "required": ["name", "online", "storage", "docker", "dockerProxy", "proxy", "negativeCache", "httpClient"],
    "properties": {
        "name": {"type": "string"},
        "online": {"type": "boolean"},
        "storage": {"$ref": "#/components/schemas/Storage"},
        "docker": {"$ref": "#/components/schemas/Docker"},
        "dockerProxy": {"$ref": "#/components/schemas/DockerProxy"},
        "cleanup": {
            "type": "object",
            "properties": {"policyNames": {"type": "array", "items": {"type": "string"}}},
        },
        "proxy": {"$ref": "#/components/schemas/Proxy"},
        "negativeCache": {"$ref": "#/components/schemas/NegativeCache"},
        "httpClient": {"$ref": "#/components/schemas/HttpClient"},
    },
}
DOCKER_COMPONENTS = {
    "Storage": {
        "type": "object",
        "required": ["blobStoreName", "strictContentTypeValidation"],
        "properties": {
            "blobStoreName": {"type": "string"},
            "strictContentTypeValidation": {"type": "boolean"},
        },
    },
    "Docker": {
        "type": "object",
        "required": ["v1Enabled", "forceBasicAuth"],
        "properties": {
            "v1Enabled": {"type": "boolean"},
            "forceBasicAuth": {"type": "boolean"},
            "httpPort": {"type": "integer"},
            "pathEnabled": {"type": "boolean"},
            "subdomain": {"type": "string"},
        },
    },
    "DockerProxy": {
        "type": "object",
        "properties": {"indexType": {"type": "string"}, "indexUrl": {"type": "string"}},
    },
    "Proxy": {
        "type": "object",
        "properties": {
            "remoteUrl": {"type": "string"},
            "contentMaxAge": {"type": "integer"},
            "metadataMaxAge": {"type": "integer"},
        },
    },
    "NegativeCache": {
        "type": "object",
        "properties": {"enabled": {"type": "boolean"}, "timeToLive": {"type": "integer"}},
    },
    "HttpClient": {
        "type": "object",
        "properties": {
            "blocked": {"type": "boolean"},
            "autoBlock": {"type": "boolean"},
            "connection": {
                "type": "object",
                "properties": {"timeout": {"type": "integer"}},
            },
            "authentication": {
                "type": "object",
                "properties": {"username": {"type": "string"}, "password": {"type": "string"}},
            },
        },
    },
}


def existing_docker_repository(force_basic_auth=True):
    return {
        "name": "docker-proxy",
        "url": "http://nexus/repository/docker-proxy",
        "format": "docker",
        "type": "proxy",
        "online": True,
        "storage": {
            "blobStoreName": "custom-store",
            "strictContentTypeValidation": False,
            "writePolicy": "ALLOW",
        },
        "docker": {
            "v1Enabled": False,
            "forceBasicAuth": force_basic_auth,
            "httpPort": 18082,
            "httpsPort": None,
            "pathEnabled": True,
            "subdomain": None,
        },
        "dockerProxy": {"indexType": "REGISTRY", "indexUrl": "https://mirror.invalid"},
        "proxy": {
            "remoteUrl": "https://mirror.invalid",
            "contentMaxAge": 31,
            "metadataMaxAge": 47,
        },
        "negativeCache": {"enabled": False, "timeToLive": 19},
        "httpClient": {
            "blocked": False,
            "autoBlock": False,
            "connection": {"timeout": 12},
            "authentication": {"username": "remote-user", "password": "remote-secret"},
        },
        "cleanup": {"policyNames": ["keep-policy"]},
    }


class PayloadTests(unittest.TestCase):
    def setUp(self):
        fd, name = tempfile.mkstemp()
        os.close(fd)
        self.env_file = Path(name)
        self.env_file.write_text(
            "NEXUS_PASSWORD=test-password\n"
            "DOCKER_REMOTE_URL=https://docker-mirror.liara.ir\n"
            "UBUNTU_REMOTE_URL=http://archive.ubuntu.com/ubuntu/\n"
            "DEBIAN_REMOTE_URL=http://deb.debian.org/debian/\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.env_file.unlink(missing_ok=True)

    def test_docker_payload_uses_configured_remote(self):
        payload = docker.build_payload(Config(self.env_file))
        self.assertEqual(payload["proxy"]["remoteUrl"], "https://docker-mirror.liara.ir")
        self.assertEqual(payload["docker"]["httpPort"], 8082)
        self.assertEqual(payload["docker"]["v1Enabled"], False)
        self.assertIs(payload["docker"]["forceBasicAuth"], False)

    def test_format_payload_builders(self):
        config = Config(self.env_file)
        self.assertEqual(pypi.build_payload(config)["proxy"]["remoteUrl"], "https://pypi.org/")
        self.assertEqual(npm.build_payload(config)["proxy"]["remoteUrl"], "https://registry.npmjs.org/")
        self.assertEqual(helm.build_payload(config)["proxy"]["remoteUrl"], "https://charts.helm.sh/stable")

    def test_apt_payload_is_format_specific_and_separate(self):
        ubuntu = apt.build_payload(Config(self.env_file), "ubuntu")
        debian = apt.build_payload(Config(self.env_file), "debian")
        self.assertEqual(ubuntu["apt"]["distribution"], "jammy")
        self.assertEqual(debian["apt"]["distribution"], "stable")
        self.assertFalse(ubuntu["apt"]["flat"])

    def test_drift_detects_changed_remote_url(self):
        existing = {"name": "docker-proxy", "proxy": {"remoteUrl": "https://registry-1.docker.io"}}
        desired = {"name": "docker-proxy", "proxy": {"remoteUrl": "https://docker-mirror.liara.ir"}}
        self.assertIn("proxy", find_drift(existing, desired))

    def test_missing_required_config_is_reported(self):
        config = Config(self.env_file)
        with self.assertRaises(ValueError):
            config.require(["NEXUS_PASSWORD", "DOES_NOT_EXIST"])

    def test_validate_configuration_does_not_need_nexus_connection(self):
        self.assertEqual(validate_configuration(self.env_file), 0)

    def test_validate_configuration_rejects_invalid_url(self):
        self.env_file.write_text(
            "NEXUS_PASSWORD=test-password\n"
            "DOCKER_REMOTE_URL=file:///tmp/registry\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "DOCKER_REMOTE_URL"):
            validate_configuration(self.env_file)

    def test_existing_docker_update_preserves_settings_and_verifies_result(self):
        repository = existing_docker_repository()
        client = Mock()
        updated = existing_docker_repository(force_basic_auth=False)
        client.request.side_effect = lambda method, path, payload=None: (
            None if method == "PUT" else updated
        )

        changed = ensure_anonymous_docker_pulls(
            client,
            "docker-proxy",
            repository,
            DOCKER_REQUEST_SCHEMA,
            DOCKER_COMPONENTS,
        )

        self.assertTrue(changed)
        put_call = next(call for call in client.request.call_args_list if call.args[0] == "PUT")
        payload = put_call.args[2]
        self.assertFalse(payload["docker"]["forceBasicAuth"])
        self.assertEqual(payload["docker"]["httpPort"], 18082)
        self.assertTrue(payload["docker"]["pathEnabled"])
        self.assertEqual(payload["dockerProxy"], {"indexType": "REGISTRY", "indexUrl": "https://mirror.invalid"})
        self.assertEqual(payload["proxy"]["remoteUrl"], "https://mirror.invalid")
        self.assertEqual(payload["storage"]["blobStoreName"], "custom-store")
        self.assertEqual(payload["negativeCache"], {"enabled": False, "timeToLive": 19})
        self.assertEqual(payload["httpClient"]["connection"]["timeout"], 12)
        self.assertEqual(payload["httpClient"]["authentication"]["password"], "remote-secret")
        self.assertEqual(payload["cleanup"], {"policyNames": ["keep-policy"]})
        self.assertNotIn("url", payload)
        self.assertNotIn("format", payload)
        self.assertNotIn("type", payload)
        self.assertNotIn("writePolicy", payload["storage"])
        self.assertEqual(client.request.call_args_list[-1].args[:2], (
            "GET",
            "/service/rest/v1/repositories/docker/proxy/docker-proxy",
        ))

    def test_repeated_docker_provisioning_skips_update_when_already_enabled(self):
        client = Mock()
        changed = ensure_anonymous_docker_pulls(
            client,
            "docker-proxy",
            existing_docker_repository(force_basic_auth=False),
            DOCKER_REQUEST_SCHEMA,
            DOCKER_COMPONENTS,
        )
        self.assertFalse(changed)
        client.request.assert_not_called()

    def test_missing_force_basic_auth_field_is_reported_as_unsupported(self):
        schema = {
            "openapi": "3.0.0",
            "info": {"version": "older"},
            "paths": {
                "/v1/repositories/docker/proxy/{repositoryName}": {
                    "get": {
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/DockerRepository"}
                                    }
                                }
                            }
                        }
                    },
                    "put": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/DockerRequest"}
                                }
                            }
                        }
                    },
                }
            },
            "components": {
                "schemas": {
                    "DockerRequest": {
                        "properties": {"docker": {"$ref": "#/components/schemas/Docker"}}
                    },
                    "Docker": {"properties": {"v1Enabled": {"type": "boolean"}}},
                    "DockerRepository": {
                        "properties": {"docker": {"$ref": "#/components/schemas/DockerResponse"}}
                    },
                    "DockerResponse": {
                        "properties": {"forceBasicAuth": {"type": "boolean"}}
                    },
                }
            },
        }
        client = Mock()
        client.request.return_value = schema
        with self.assertRaisesRegex(NexusError, "does not expose the boolean docker.forceBasicAuth"):
            docker_proxy_request_schema(client)

    def test_docker_update_api_failure_is_actionable(self):
        client = Mock()
        client.request.side_effect = NexusError("HTTP 400")
        with self.assertRaisesRegex(NexusError, "Could not enable anonymous Docker pulls"):
            ensure_anonymous_docker_pulls(
                client,
                "docker-proxy",
                existing_docker_repository(),
                DOCKER_REQUEST_SCHEMA,
                DOCKER_COMPONENTS,
            )

    def test_post_update_verification_rejects_unchanged_auth_setting(self):
        client = Mock()
        client.request.side_effect = lambda method, path, payload=None: (
            None if method == "PUT" else existing_docker_repository(force_basic_auth=True)
        )
        with self.assertRaisesRegex(NexusError, "Anonymous Docker pulls are not enabled"):
            ensure_anonymous_docker_pulls(
                client,
                "docker-proxy",
                existing_docker_repository(),
                DOCKER_REQUEST_SCHEMA,
                DOCKER_COMPONENTS,
            )

    def test_creation_response_requires_anonymous_pull_setting(self):
        with self.assertRaisesRegex(NexusError, "Anonymous Docker pulls are not enabled"):
            verify_anonymous_docker_pulls(existing_docker_repository(), "docker-proxy")

    def test_create_docker_repository_posts_anonymous_pull_setting(self):
        repository = existing_docker_repository(force_basic_auth=False)
        client = Mock()
        summaries = iter((None, {"name": "docker-proxy", "format": "docker", "type": "proxy"}))

        def request(method, path, payload=None):
            if path == "/service/rest/v1/repositories/docker-proxy":
                return next(summaries)
            if path == "/service/rest/v1/repositories/docker/proxy/docker-proxy":
                return repository
            if path == "/service/rest/v1/security/anonymous":
                return {"enabled": False, "userId": "anonymous"}
            if path == "/service/rest/v1/security/realms/active":
                return []
            return None

        client.request.side_effect = request
        with patch("src.provisioner.provisioner.NexusClient", return_value=client), patch(
            "src.provisioner.provisioner.docker_proxy_request_schema",
            return_value=(DOCKER_REQUEST_SCHEMA, DOCKER_COMPONENTS),
        ):
            result = provision("docker", self.env_file)

        self.assertEqual(result, 0)
        post_call = next(
            call for call in client.request.call_args_list if call.args[:2] == (
                "POST",
                "/service/rest/v1/repositories/docker/proxy",
            )
        )
        self.assertFalse(post_call.args[2]["docker"]["forceBasicAuth"])


if __name__ == "__main__":
    unittest.main()
