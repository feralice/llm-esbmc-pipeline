class DbusHelper:
    def publish_battery(self, loop) -> None:
        """
        Publishes the battery data to dbus.
        This is called every battery.poll_interval milli second as set up per battery type to read and update the data
        or as callback when data is received for some battery types.

        :param loop: The main loop of the driver.
        """
        RETRY_CYCLE_SHORT_COUNT = 10
        RETRY_CYCLE_LONG_COUNT = 60
        recovery_failed = False

        try:
            # Call the battery's refresh_data function
            _refresh_start = time()
            result = self.battery.refresh_data()
            self.battery.last_refresh_duration = time() - _refresh_start

            # Check if external sensor is still connected
            if utils.EXTERNAL_SENSOR_DBUS_DEVICE is not None and (
                utils.EXTERNAL_SENSOR_DBUS_PATH_CURRENT is not None or utils.EXTERNAL_SENSOR_DBUS_PATH_SOC is not None
            ):
                # Check if external sensor was and is still connected
                if self.battery.dbus_external_objects is not None and utils.EXTERNAL_SENSOR_DBUS_DEVICE not in get_bus(self._dbusname).list_names():
                    logger.error("External current sensor was disconnected, falling back to internal sensor")
                    self.battery.dbus_external_objects = None

                # Check if external current sensor was not connected and is now connected
                elif self.battery.dbus_external_objects is None and utils.EXTERNAL_SENSOR_DBUS_DEVICE in get_bus(self._dbusname).list_names():
                    logger.info("External current sensor was connected, switching to external sensor")
                    self.battery.setup_external_sensor()

            if result:
                # reset error count, if last error was more than 60 seconds ago
                if self.error["count"] > 0 and self.error["timestamp_last"] < int(time()) - 60:
                    self.error["cleared"] = True
                    self.error["count"] = 0
                    self.error["timestamp_first"] = None
                    self.error["timestamp_last"] = None

                    # reset BMS cable alarm
                    self.bms_cable_alarm = 0

                    # show info that battery is reconnected and stable again
                    logger.info(">>> Battery reconnected <<<")

                self.battery.online = True
                if self.error["count"] > 0:
                    seconds_since_first_error = int(time()) - self.error["timestamp_first"]
                    self.battery.connection_info = (
                        f"Connected ({self.error['count']} errors in the last {self.battery.get_seconds_to_string(seconds_since_first_error, 3)})"
                    )
                else:
                    self.battery.connection_info = "Connected"

                # reset cell voltages good
                if self.cell_voltages_good is not None:
                    self.cell_voltages_good = None

                # Calculate the values for the battery
                self.battery.set_calculated_data()

                # Adjust temperature readings
                self.battery.temperature_1 = (self.battery.temperature_1 * utils.TEMPERATURE_1_ADJUST[1]) + utils.TEMPERATURE_1_ADJUST[0]
                self.battery.temperature_2 = (self.battery.temperature_2 * utils.TEMPERATURE_2_ADJUST[1]) + utils.TEMPERATURE_2_ADJUST[0]
                self.battery.temperature_3 = (self.battery.temperature_3 * utils.TEMPERATURE_3_ADJUST[1]) + utils.TEMPERATURE_3_ADJUST[0]
                self.battery.temperature_4 = (self.battery.temperature_4 * utils.TEMPERATURE_4_ADJUST[1]) + utils.TEMPERATURE_4_ADJUST[0]
                self.battery.temperature_mos = (self.battery.temperature_mos * utils.TEMPERATURE_MOS_ADJUST[1]) + utils.TEMPERATURE_MOS_ADJUST[0]

                # This is to manage CVCL
                self.battery.manage_charge_voltage()

                # This is to manage CCL\DCL
                self.battery.manage_charge_and_discharge_current()

                # Manage battery error code reset
                # Check if the error code should be reset every hour
                if self.battery.error_code_last_reset_check < int(time()) - 3600:
                    # Check if the error code should be reset
                    self.battery.manage_error_code_reset()
                    # Update the last check time
                    self.battery.error_code_last_reset_check = int(time())

                # Manage battery state, if not set to error (10)
                # change state from initializing to running, if there is no error
                if self.battery.state == 0:
                    self.battery.state = 9

                # change state from running to standby, if charging and discharging is not allowed
                if self.battery.state == 9 and not self.battery.get_allow_to_charge() and not self.battery.get_allow_to_discharge():
                    self.battery.state = 14

                # change state from standby to running, if charging or discharging is allowed
                if self.battery.state == 14 and (self.battery.get_allow_to_charge() or self.battery.get_allow_to_discharge()):
                    self.battery.state = 9

            else:
                # update error variables
                if self.error["count"] == 0:
                    self.error["timestamp_first"] = int(time())

                self.error["count"] += 1
                self.error["timestamp_last"] = int(time())

                # show errors only if there are more than 1
                if self.error["count"] > 1:
                    time_since_first_error = self.error["timestamp_last"] - self.error["timestamp_first"]

                    # check if the cell voltages are good to go for some minutes
                    if self.cell_voltages_good is None:
                        self.cell_voltages_good = (
                            True
                            if self.battery.get_min_cell_voltage() > utils.BLOCK_ON_DISCONNECT_VOLTAGE_MIN
                            and self.battery.get_max_cell_voltage() < utils.BLOCK_ON_DISCONNECT_VOLTAGE_MAX
                            else False
                        )

                    # set disconnect threshold time
                    if self.disconnect_threshold is None:
                        self.disconnect_threshold = RETRY_CYCLE_LONG_COUNT if utils.BLOCK_ON_DISCONNECT else utils.BLOCK_ON_DISCONNECT_TIMEOUT_MINUTES * 60

                    # if the battery did not update in 10 second, it's assumed to be offline
                    if time_since_first_error >= RETRY_CYCLE_SHORT_COUNT:

                        if self.battery.online and self.error["cleared"]:
                            # set battery offline
                            self.battery.online = False
                            self.error["cleared"] = False

                            # reset the battery values
                            logger.error(">>> ERROR: Battery does not respond, init/reset values <<<")
                            logger.error(
                                f"    BLOCK_ON_DISCONNECT is {'enabled' if utils.BLOCK_ON_DISCONNECT else 'disabled'}. "
                                + f"Exit in {self.disconnect_threshold} seconds if recovery does not occur."
                            )

                            if not utils.BLOCK_ON_DISCONNECT:
                                logger.error(
                                    "    |- Cell voltages are"
                                    + ("" if self.cell_voltages_good else " NOT")
                                    + " in a safe threshold to proceed with charging/discharging without communication to the battery."
                                )
                                logger.error(
                                    "    |- "
                                    + f"Min cell voltage: {self.battery.get_min_cell_voltage():.3f} > "
                                    + f"Min Threshold: {utils.BLOCK_ON_DISCONNECT_VOLTAGE_MIN:.3f} --> "
                                    + ("OK" if self.battery.get_min_cell_voltage() > utils.BLOCK_ON_DISCONNECT_VOLTAGE_MIN else "NOT OK")
                                )
                                logger.error(
                                    "    |- "
                                    + f"Max cell voltage: {self.battery.get_max_cell_voltage():.3f} < "
                                    + f"Max threshold: {utils.BLOCK_ON_DISCONNECT_VOLTAGE_MAX:.3f} --> "
                                    + ("OK" if self.battery.get_max_cell_voltage() < utils.BLOCK_ON_DISCONNECT_VOLTAGE_MAX else "NOT OK")
                                )

                            self.battery.init_values()

                    # set connection info
                    remaining = self.disconnect_threshold - time_since_first_error
                    self.battery.connection_info = (
                        f"Lost for: {self.battery.get_seconds_to_string(time_since_first_error, 3)} | "
                        + f"Disconnect in: {self.battery.get_seconds_to_string(remaining, 3)} | "
                        + f"Threshold: {self.battery.get_seconds_to_string(self.disconnect_threshold, 3)}"
                    )

                    # set BMS cable alarm to warning
                    self.bms_cable_alarm = (
                        1
                        if self.error["timestamp_last"] is not None
                        and self.error["timestamp_first"] is not None
                        and 60 < self.error["timestamp_last"] - self.error["timestamp_first"]
                        else 0
                    )

                    # Exit if recovery time exceeded and
                    # if BLOCK_ON_DISCONNECT is enabled or cell voltages are unsafe
                    if time_since_first_error >= RETRY_CYCLE_LONG_COUNT and (utils.BLOCK_ON_DISCONNECT or not self.cell_voltages_good):
                        recovery_failed = True
                    # Exit if extended recovery time exceeded
                    # This is only possible if cell voltages are good and BLOCK_ON_DISCONNECT is disabled else it would have exited earlier
                    elif time_since_first_error >= self.disconnect_threshold:
                        recovery_failed = True

            # publish all the data from the battery object to dbus
            self.publish_dbus()

            # upload telemetry data
            self.telemetry_upload()

            # check if recovery failed and exit the loop to restart the driver
            # do this after publishing to dbus to set the alert from warning to error state
            if recovery_failed:
                # set BMS cable alarm to error before exiting
                self._dbusservice["/Alarms/BmsCable"] = 2
                logger.error(f">>> Battery did not recover in {time_since_first_error} s. Exit driver...")
                loop.quit()

        except Exception:
            traceback.print_exc()
            loop.quit()
