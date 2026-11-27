from gdo.core.MethodCronjob import MethodCronjob
from gdo.currency.method.update import update


class cronjob(MethodCronjob):
    def gdo_run_at(self):
        return '0 17 * * *'

    def gdo_execute(self):
        return update().gdo_execute()
