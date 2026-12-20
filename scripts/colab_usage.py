"""Use the same ADC client as google-colab-cli 0.8.1, before display rounding."""
import json
from colab_cli.auth import AuthProvider
from colab_cli.common import state

state.auth_provider = AuthProvider.ADC
info = state.client.get_consumption_user_info()
print(json.dumps([info.paid_compute_units_balance, info.consumption_rate_hourly,
                  info.assignments_count], allow_nan=False))
