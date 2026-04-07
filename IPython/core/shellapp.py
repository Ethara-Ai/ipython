# encoding: utf-8
"""
A mixin for :class:`~IPython.core.application.Application` classes that
launch InteractiveShell instances, load extensions, etc.
"""

# Copyright (c) IPython Development Team.
# Distributed under the terms of the Modified BSD License.

import glob
from itertools import chain
import os
import sys
import typing as t

from traitlets.config.application import boolean_flag
from traitlets.config.configurable import Configurable
from traitlets.config.loader import Config
from IPython.core.application import SYSTEM_CONFIG_DIRS, ENV_CONFIG_DIRS
from IPython.utils.contexts import preserve_keys
from IPython.utils.path import filefind
from traitlets import (
    Unicode,
    Instance,
    List,
    Bool,
    CaselessStrEnum,
    observe,
    DottedObjectName,
    Undefined,
)
from IPython.terminal import pt_inputhooks

# -----------------------------------------------------------------------------
# Aliases and Flags
# -----------------------------------------------------------------------------

gui_keys = tuple(sorted(pt_inputhooks.backends) + sorted(pt_inputhooks.aliases))

shell_flags = {}

addflag = lambda *args: shell_flags.update(boolean_flag(*args))
addflag(
    "autoindent",
    "InteractiveShell.autoindent",
    "Turn on autoindenting.",
    "Turn off autoindenting.",
)
addflag(
    "automagic",
    "InteractiveShell.automagic",
    """Turn on the auto calling of magic commands. Type %%magic at the
        IPython  prompt  for  more information.""",
        'Turn off the auto calling of magic commands.'
)
addflag('pdb', 'InteractiveShell.pdb',
    "Enable auto calling the pdb debugger after every exception.",
    "Disable auto calling the pdb debugger after every exception."
)
addflag('pprint', 'PlainTextFormatter.pprint',
    "Enable auto pretty printing of results.",
    "Disable auto pretty printing of results."
)
addflag('color-info', 'InteractiveShell.color_info',
    """IPython can display information about objects via a set of functions,
    and optionally can use colors for this, syntax highlighting
    source code and various other elements. This is on by default, but can cause
    problems with some pagers. If you see such problems, you can disable the
    colours.""",
    "Disable using colors for info related things."
)
addflag('ignore-cwd', 'InteractiveShellApp.ignore_cwd',
        "Exclude the current working directory from sys.path",
        "Include the current working directory in sys.path",
)
nosep_config = Config()
nosep_config.InteractiveShell.separate_in = ''
nosep_config.InteractiveShell.separate_out = ''
nosep_config.InteractiveShell.separate_out2 = ''

shell_flags['nosep']=(nosep_config, "Eliminate all spacing between prompts.")
shell_flags['pylab'] = (
    {'InteractiveShellApp' : {'pylab' : 'auto'}},
    """Pre-load matplotlib and numpy for interactive use with
    the default matplotlib backend. The exact options available
    depend on what Matplotlib provides at runtime.""",
)
shell_flags['matplotlib'] = (
    {'InteractiveShellApp' : {'matplotlib' : 'auto'}},
    """Configure matplotlib for interactive use with
    the default matplotlib backend. The exact options available
    depend on what Matplotlib provides at runtime.""",
)

# it's possible we don't want short aliases for *all* of these:
shell_aliases = dict(
    autocall="InteractiveShell.autocall",
    colors="InteractiveShell.colors",
    theme="InteractiveShell.colors",
    logfile="InteractiveShell.logfile",
    logappend="InteractiveShell.logappend",
    c="InteractiveShellApp.code_to_run",
    m="InteractiveShellApp.module_to_run",
    ext="InteractiveShellApp.extra_extensions",
    gui='InteractiveShellApp.gui',
    pylab='InteractiveShellApp.pylab',
    matplotlib='InteractiveShellApp.matplotlib',
)
shell_aliases['cache-size'] = 'InteractiveShell.cache_size'


# -----------------------------------------------------------------------------
# Traitlets
# -----------------------------------------------------------------------------


class MatplotlibBackendCaselessStrEnum(CaselessStrEnum):
    """An enum of Matplotlib backend strings where the case should be ignored.

    Prior to Matplotlib 3.9.0 the list of valid backends is hardcoded in
    pylabtools.backends. After that, Matplotlib manages backends.

    The list of valid backends is determined when it is first needed to avoid
    wasting unnecessary initialisation time.
    """

    def __init__(
        self: CaselessStrEnum[t.Any],
        default_value: t.Any = Undefined,
        **kwargs: t.Any,
    ) -> None:
        super().__init__(None, default_value=default_value, **kwargs)

    def __getattribute__(self, name):
        if name == "values" and object.__getattribute__(self, name) is None:
            from IPython.core.pylabtools import _list_matplotlib_backends_and_gui_loops

            self.values = _list_matplotlib_backends_and_gui_loops()
        return object.__getattribute__(self, name)


#-----------------------------------------------------------------------------
# Main classes and functions
#-----------------------------------------------------------------------------

class InteractiveShellApp(Configurable):
    """A Mixin for applications that start InteractiveShell instances.

    Provides configurables for loading extensions and executing files
    as part of configuring a Shell environment.

    The following methods should be called by the :meth:`initialize` method
    of the subclass:

      - :meth:`init_path`
      - :meth:`init_shell` (to be implemented by the subclass)
      - :meth:`init_gui_pylab`
      - :meth:`init_extensions`
      - :meth:`init_code`
    """
    extensions = List(Unicode(),
        help="A list of dotted module names of IPython extensions to load."
    ).tag(config=True)

    extra_extensions = List(
        DottedObjectName(),
        help="""
        Dotted module name(s) of one or more IPython extensions to load.

        For specifying extra extensions to load on the command-line.

        .. versionadded:: 7.10
        """,
    ).tag(config=True)

    reraise_ipython_extension_failures = Bool(False,
        help="Reraise exceptions encountered loading IPython extensions?",
    ).tag(config=True)

    # Extensions that are always loaded (not configurable)
    default_extensions = List(Unicode(), [u'storemagic']).tag(config=False)

    hide_initial_ns = Bool(True,
        help="""Should variables loaded at startup (by startup files, exec_lines, etc.)
        be hidden from tools like %who?"""
    ).tag(config=True)

    exec_files = List(Unicode(),
        help="""List of files to run at IPython startup."""
    ).tag(config=True)
    exec_PYTHONSTARTUP = Bool(True,
        help="""Run the file referenced by the PYTHONSTARTUP environment
        variable at IPython startup."""
    ).tag(config=True)
    file_to_run = Unicode('',
        help="""A file to be run""").tag(config=True)

    exec_lines = List(Unicode(),
        help="""lines of code to run at IPython startup."""
    ).tag(config=True)
    code_to_run = Unicode("", help="Execute the given command string.").tag(config=True)
    module_to_run = Unicode("", help="Run the module as a script.").tag(config=True)
    gui = CaselessStrEnum(
        gui_keys,
        allow_none=True,
        help="Enable GUI event loop integration with any of {0}.".format(gui_keys),
    ).tag(config=True)
    matplotlib = MatplotlibBackendCaselessStrEnum(
        allow_none=True,
        help="""Configure matplotlib for interactive use with
        the default matplotlib backend. The exact options available
        depend on what Matplotlib provides at runtime.""",
    ).tag(config=True)
    pylab = MatplotlibBackendCaselessStrEnum(
        allow_none=True,
        help="""Pre-load matplotlib and numpy for interactive use,
        selecting a particular matplotlib backend and loop integration.
        The exact options available depend on what Matplotlib provides at runtime.
        """,
    ).tag(config=True)
    pylab_import_all = Bool(
        True,
        help="""If true, IPython will populate the user namespace with numpy, pylab, etc.
        and an ``import *`` is done from numpy and pylab, when using pylab mode.

        When False, pylab mode should not import any names into the user namespace.
        """,
    ).tag(config=True)
    ignore_cwd = Bool(
        False,
        help="""If True, IPython will not add the current working directory to sys.path.
        When False, the current working directory is added to sys.path, allowing imports
        of modules defined in the current directory."""
    ).tag(config=True)
    shell = Instance('IPython.core.interactiveshell.InteractiveShellABC',
                     allow_none=True)
    # whether interact-loop should start
    interact = Bool(True)

    user_ns = Instance(dict, args=None, allow_none=True)
    @observe('user_ns')
    def _user_ns_changed(self, change):
        pass

    def init_path(self):
        """Add current working directory, '', to sys.path

        Unless disabled by ignore_cwd config or sys.flags.safe_path.

        Unlike Python's default, we insert before the first `site-packages`
        or `dist-packages` directory,
        so that it is after the standard library.

        .. versionchanged:: 7.2
            Try to insert after the standard library, instead of first.
        .. versionchanged:: 8.0
            Allow optionally not including the current directory in sys.path
        .. versionchanged:: 9.7
            Respect sys.flags.safe_path (PYTHONSAFEPATH and -P flag)
        """
        pass

    def init_shell(self):
        raise NotImplementedError("Override in subclasses")

    def init_gui_pylab(self):
        """Enable GUI event loop integration, taking pylab into account."""
        pass

    def init_extensions(self):
        """Load all IPython extensions in IPythonApp.extensions.

        This uses the :meth:`ExtensionManager.load_extensions` to load all
        the extensions listed in ``self.extensions``.
        """
        pass

    def init_code(self):
        """run the pre-flight code, specified via exec_lines"""
        pass

    def _run_exec_lines(self):
        """Run lines of code in IPythonApp.exec_lines in the user's namespace."""
        pass

    def _exec_file(self, fname, shell_futures=False):
        pass

    def _run_startup_files(self):
        """Run files from profile startup directory"""
        pass

    def _run_exec_files(self):
        """Run files from IPythonApp.exec_files"""
        pass

    def _run_cmd_line_code(self):
        """Run code or file specified at the command-line"""
        pass

    def _run_module(self):
        """Run module specified at the command-line."""
        pass
