Solarbank 2
===========

.. seealso:: :doc:`technical_solarbank`

.. warning::

   A Solarbank 2 accepts the legacy confer with no account check, and a Solarbank 1 schedule (``405e``) sent to it after that confer factory-resets it. Never send ``005e`` schedule frames to a Solarbank 2, and treat the legacy confer on it as destructive.

.. autoclass:: SolixBLE.Solarbank2
   :members: 
   :inherited-members: connect, disconnect, add_callback, remove_callback, connected, available, address, name, supports_telemetry, last_update
   :special-members: __init__
   :member-order: groupwise
   :no-index:
