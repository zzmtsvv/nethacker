from adapter import AutoAscendDriver
import roles


def make_agent():
    roles.apply('bar-orc-cha-fem')
    return AutoAscendDriver()
