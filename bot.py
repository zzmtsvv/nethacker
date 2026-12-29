from adapter import AutoAscendDriver
import roles


def make_agent():
    roles.apply('hea-hum-neu-mal')
    return AutoAscendDriver()
