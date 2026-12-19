from . import apt, docker, helm, npm, pypi

REPOSITORIES = {
    "docker": docker,
    "pypi": pypi,
    "npm": npm,
    "helm": helm,
    "ubuntu": apt,
    "debian": apt,
}
