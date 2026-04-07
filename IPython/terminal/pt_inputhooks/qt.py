import sys
import os
from IPython.external.qt_for_kernel import QtCore, QtGui, enum_helper
from IPython import get_ipython

# If we create a QApplication, QEventLoop, or a QTimer, keep a reference to them
# so that they don't get garbage collected or leak memory when created multiple times.
_appref = None
_eventloop = None
_timer = None
_already_warned = False


def _exec(obj):
    # exec on PyQt6, exec_ elsewhere.
    pass


def _reclaim_excepthook():
    pass


def inputhook(context):
    pass
