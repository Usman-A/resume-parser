"""Test configuration for global warning filtering."""

import warnings

warnings.filterwarnings("ignore", message=r".*SwigPyPacked.*", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=r".*SwigPyObject.*", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=r".*swigvarlink.*", category=DeprecationWarning)
