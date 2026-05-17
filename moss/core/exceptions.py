class MOSSError(Exception):
    pass


class ConfigError(MOSSError):
    pass


class ModelClientError(MOSSError):
    pass