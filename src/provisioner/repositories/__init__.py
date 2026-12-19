from . import apt, docker, helm, npm, pypi

REPOSITORIES = {
    "docker": docker,
    "kubernetes": docker,
    "ghcr": docker,
    "gcr": docker,
    "quay": docker,
    "pypi": pypi,
    "npm": npm,
    "helm": helm,
    "ubuntu": apt,
    "debian": apt,
}
