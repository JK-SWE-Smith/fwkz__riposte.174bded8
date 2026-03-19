import argparse
import atexit
from pathlib import Path
import readline
import shlex
from typing import Callable, Dict, Iterable, List, Optional, Sequence

from . import input_streams
from .command import Command
from .exceptions import CommandError, RiposteException, StopRiposteException
from .printer.mixins import PrinterMixin
from .printer.thread import PrinterThread


def is_libedit():
    return readline.__doc__ and "libedit" in readline.__doc__


class Riposte(PrinterMixin):

    def __init__(self, prompt: str='riposte:~ $ ', banner: Optional[str]=
        None, history_file: Path=Path.home() / '.riposte', history_length:
        int=100):
        """TODO: Implement this function"""
        self.prompt_string = prompt
        self.banner = banner
        self.history_file = history_file
        self.history_length = history_length
        self.commands: Dict[str, Command] = {}
        
        # Initialize printer thread
        self._printer = PrinterThread()
        self._printer.start()
        atexit.register(self._printer.stop)
        
        # Setup history and completer
        self._setup_history(history_file, history_length)
        self._setup_completer()
        
        # Initialize CLI
        self._parser = argparse.ArgumentParser()
        self.setup_cli()

    @staticmethod
    def _setup_history(history_file: Path, history_length: int) ->None:
        """TODO: Implement this function"""
        if history_file.exists():
            readline.read_history_file(str(history_file))
        
        readline.set_history_length(history_length)
        
        def save_history():
            readline.write_history_file(str(history_file))
        
        atexit.register(save_history)

    def _setup_completer(self) ->None:
        """TODO: Implement this function"""
        if is_libedit():
            readline.parse_and_bind("bind -e")
            readline.parse_and_bind("bind '\t' emacs-next-history")
        else:
            readline.parse_and_bind("tab: complete")
        
        readline.set_completer(self._complete)

    def _complete(self, text: str, state: int) ->Optional[Sequence[str]]:
        """Return the next possible completion for `text`.

        If a command has not been entered, then complete against command list.
        Otherwise try to call specific command completer function to get list
        of completions.
        """
        if state == 0:
            # Get the current line being completed
            line = readline.get_line_buffer()
            start_index = readline.get_begidx()
            end_index = readline.get_endidx()
            
            # Check if we're completing the command (first word)
            if start_index == 0 or (start_index > 0 and line[start_index - 1] == ' '):
                # Complete command name
                completions = self._raw_command_completer(text, line, start_index, end_index)
                self._completions = completions
            else:
                # Try to complete arguments using command's completer
                parsed = self._parse_line(line)
                if parsed:
                    command_name = parsed[0]
                    try:
                        command = self._get_command(command_name)
                        if command.completer:
                            self._completions = command.completer(text, line, start_index, end_index)
                        else:
                            self._completions = []
                    except CommandError:
                        self._completions = []
                else:
                    self._completions = []
        
        if state < len(self._completions):
            return self._completions[state]
        return None

    def contextual_complete(self) ->List[str]:
        """Entry point for contextual tab completion.

        Entry point for contextual tab completion depending on `Riposte` app
        state. Overwrite this method to suggest suitable commands.
        """
        return list(self.commands.keys())

    def _raw_command_completer(self, text, line, start_index, end_index
        ) ->List[str]:
        """Complete command w/o any argument"""
        commands = self.contextual_complete()
        if text:
            return [cmd for cmd in commands if cmd.startswith(text)]
        return commands

    @staticmethod
    def _split_inline_commands(line: str) ->List[str]:
        """Split multiple inline commands."""
        # Split by semicolon, stripping whitespace from each command
        return [cmd.strip() for cmd in line.split(';') if cmd.strip()]

    @staticmethod
    def _parse_line(line: str) ->List[str]:
        """Split input line into command's name and its arguments."""
        try:
            return shlex.split(line)
        except ValueError:
            return line.split()

    def _get_command(self, command_name: str) ->Command:
        """Resolve command name into registered `Command` object."""
        if command_name not in self.commands:
            raise CommandError(f"Command '{command_name}' not found")
        return self.commands[command_name]

    def setup_cli(self):
        """Initialize CLI

        Overwrite this method in case of adding custom arguments.
        """
        self._parser.description = "Riposte CLI"

    def parse_cli_arguments(self) ->None:
        """Parse passed CLI arguments

        Overwrite this method in order to parse custom CLI arguments.
        """
        self._args = self._parser.parse_args()

    @property
    def prompt(self):
        """Entrypoint for customizing prompt

        Please overwrite this method to provide contextual prompt depending on
        different state of `Riposte` app.
        """
        return self.prompt_string

    def command(self, name: str, description: str='', guides: Dict[str,
        Iterable[Callable]]=None) ->Callable:
        """Decorator for bounding command with handling function."""
        def decorator(func: Callable) ->Callable:
            cmd = Command(name=name, description=description, handler=func, guides=guides)
            self.commands[name] = cmd
            return func
        return decorator

    def complete(self, command: str) ->Callable:
        """Decorator for bounding complete function with `Command`."""
        def decorator(func: Callable) ->Callable:
            cmd = self._get_command(command)
            cmd.completer = func
            return func
        return decorator

    def _process(self) ->None:
        """Process input provided by the input stream.

        Get provided input, parse it, pick appropriate handling
        function and execute it.
        """
        line = self._input_stream.readline(self.prompt)
        
        if line is None:
            raise StopRiposteException()
        
        line = line.strip()
        if not line:
            return
        
        # Add to history
        readline.add_history(line)
        
        # Split inline commands
        commands = self._split_inline_commands(line)
        
        for cmd_line in commands:
            parsed = self._parse_line(cmd_line)
            if not parsed:
                continue
            
            command_name = parsed[0]
            args = parsed[1:]
            
            try:
                command = self._get_command(command_name)
                command.execute(args, printer=self._printer)
            except CommandError as e:
                self._printer.print(str(e))
            except StopRiposteException:
                raise
            except Exception as e:
                self._printer.print(f"Error: {str(e)}")

    def run(self) ->None:
        """TODO: Implement this function"""
        if self.banner:
            self._printer.print(self.banner)
        
        try:
            while True:
                try:
                    self._process()
                except StopRiposteException:
                    break
                except RiposteException as e:
                    self._printer.print(str(e))
        finally:
            self._printer.stop()
