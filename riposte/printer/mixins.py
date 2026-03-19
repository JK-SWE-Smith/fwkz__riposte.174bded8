import sys
import typing

from riposte.printer.thread import PrintResource


class PrinterBaseMixin:
    def _print(
        self,
        *args,
        sep: typing.Optional[str] = " ",
        end: typing.Optional[str] = "\n",
        file: typing.Optional[typing.IO] = sys.stdout,
    ):
        self._printer_thread.put(
            PrintResource(content=args, sep=sep, end=end, file=file)
        )


class PrinterMixin(PrinterBaseMixin):

    def print(self, *args, **kwargs):
        """TODO: Implement this function"""
        self._print(*args, **kwargs)

    def info(self, *args, **kwargs):
        """TODO: Implement this function"""
        self._print("[INFO]", *args, **kwargs)

    def error(self, *args, **kwargs):
        """TODO: Implement this function"""
        self._print("[ERROR]", *args, **kwargs)

    def status(self, *args, **kwargs):
        """TODO: Implement this function"""
        self._print("[STATUS]", *args, **kwargs)

    def success(self, *args, **kwargs):
        """TODO: Implement this function"""
        self._print("[SUCCESS]", *args, **kwargs)
