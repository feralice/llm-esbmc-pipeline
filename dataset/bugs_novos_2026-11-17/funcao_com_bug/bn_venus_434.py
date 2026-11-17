class DbusHelper:
    def publish_dbus(self) -> None:
        """
        Publishes the battery data to dbus and refresh it.
        """
        self._dbusservice["/System/NrOfCellsPerBattery"] = self.battery.cell_count
        if utils.SOC_CALCULATION or utils.EXTERNAL_SENSOR_DBUS_PATH_SOC is not None:
            self._dbusservice["/Soc"] = round(self.battery.soc_calc, 2) if self.battery.soc_calc is not None else None
            # add original SOC for comparing
            self._dbusservice["/SocBms"] = round(self.battery.soc, 2) if self.battery.soc is not None else None
        else:
            self._dbusservice["/Soc"] = round(self.battery.soc_calc, 2) if self.battery.soc is not None else None
        self._dbusservice["/Soh"] = round(self.battery.soh, 2) if self.battery.soh is not None else None
        self._dbusservice["/Dc/0/Voltage"] = round(self.battery.voltage, 2) if self.battery.voltage is not None else None
        self._dbusservice["/Dc/0/Current"] = round(self.battery.current_calc, 2) if self.battery.current_calc is not None else None
        self._dbusservice["/Dc/0/Power"] = round(self.battery.power_calc, 2) if self.battery.power_calc is not None else None
        self._dbusservice["/Dc/0/Temperature"] = self.battery.get_temperature()
        self._dbusservice["/Capacity"] = self.battery.get_capacity_remain()
        self._dbusservice["/ConsumedAmphours"] = self.battery.get_capacity_consumed()

        midpoint, deviation = self.battery.get_midvoltage()
        if midpoint is not None:
            self._dbusservice["/Dc/0/MidVoltage"] = midpoint
            self._dbusservice["/Dc/0/MidVoltageDeviation"] = deviation

        # Update battery extras
        self._dbusservice["/State"] = self.battery.state
        # https://github.com/victronenergy/veutil/blob/master/inc/veutil/ve_regs_payload.h
        # https://github.com/victronenergy/veutil/blob/master/src/qt/bms_error.cpp
        self._dbusservice["/ErrorCode"] = self.battery.error_code
        self._dbusservice["/ConnectionInformation"] = self.battery.connection_info

        self._dbusservice["/History/DeepestDischarge"] = (
            abs(self.battery.history.deepest_discharge) * -1 if self.battery.history.deepest_discharge is not None else None
        )
        self._dbusservice["/History/LastDischarge"] = abs(self.battery.history.last_discharge) * -1 if self.battery.history.last_discharge is not None else None
        self._dbusservice["/History/AverageDischarge"] = (
            abs(self.battery.history.average_discharge) * -1 if self.battery.history.average_discharge is not None else None
        )
        self._dbusservice["/History/TotalAhDrawn"] = abs(self.battery.history.total_ah_drawn) * -1 if self.battery.history.total_ah_drawn is not None else None
        self._dbusservice["/History/ChargeCycles"] = self.battery.history.charge_cycles
        self._dbusservice["/History/FullDischarges"] = self.battery.history.full_discharges
        self._dbusservice["/History/MinimumVoltage"] = self.battery.history.minimum_voltage
        self._dbusservice["/History/MaximumVoltage"] = self.battery.history.maximum_voltage
        self._dbusservice["/History/MinimumCellVoltage"] = self.battery.history.minimum_cell_voltage
        self._dbusservice["/History/MaximumCellVoltage"] = self.battery.history.maximum_cell_voltage
        self._dbusservice["/History/TimeSinceLastFullCharge"] = (
            int(time()) - self.battery.history.timestamp_last_full_charge if self.battery.history.timestamp_last_full_charge is not None else None
        )
        self._dbusservice["/History/LowVoltageAlarms"] = self.battery.history.low_voltage_alarms
        self._dbusservice["/History/HighVoltageAlarms"] = self.battery.history.high_voltage_alarms
        self._dbusservice["/History/MinimumTemperature"] = self.battery.history.minimum_temperature
        self._dbusservice["/History/MaximumTemperature"] = self.battery.history.maximum_temperature
        self._dbusservice["/History/DischargedEnergy"] = self.battery.history.discharged_energy
        self._dbusservice["/History/ChargedEnergy"] = self.battery.history.charged_energy
        self._dbusservice["/History/Clear"] = self.battery.history.clear

        self._dbusservice["/Io/AllowToCharge"] = 1 if self.battery.get_allow_to_charge() else 0
        self._dbusservice["/Io/AllowToDischarge"] = 1 if self.battery.get_allow_to_discharge() else 0
        self._dbusservice["/Io/AllowToBalance"] = 1 if self.battery.get_allow_to_balance() else 0 if self.battery.get_allow_to_balance() is not None else None
        self._dbusservice["/Io/AllowToHeat"] = 1 if self.battery.get_allow_to_heat() else 0 if self.battery.get_allow_to_heat() is not None else None
        self._dbusservice["/System/NrOfModulesBlockingCharge"] = 0 if self.battery.get_allow_to_charge() else 1
        self._dbusservice["/System/NrOfModulesBlockingDischarge"] = 0 if self.battery.get_allow_to_discharge() else 1
        self._dbusservice["/System/NrOfModulesOnline"] = 1 if self.battery.online else 0
        self._dbusservice["/System/NrOfModulesOffline"] = 0 if self.battery.online else 1
        self._dbusservice["/System/MinCellTemperature"] = self.battery.get_min_temperature()
        self._dbusservice["/System/MinTemperatureCellId"] = self.battery.get_min_temperature_id()
        self._dbusservice["/System/MaxCellTemperature"] = self.battery.get_max_temperature()
        self._dbusservice["/System/MaxTemperatureCellId"] = self.battery.get_max_temperature_id()
        self._dbusservice["/System/MOSTemperature"] = self.battery.temperature_mos
        self._dbusservice["/System/Temperature1"] = self.battery.temperature_1
        self._dbusservice["/System/Temperature1Name"] = utils.TEMPERATURE_1_NAME
        self._dbusservice["/System/Temperature2"] = self.battery.temperature_2
        self._dbusservice["/System/Temperature2Name"] = utils.TEMPERATURE_2_NAME
        self._dbusservice["/System/Temperature3"] = self.battery.temperature_3
        self._dbusservice["/System/Temperature3Name"] = utils.TEMPERATURE_3_NAME
        self._dbusservice["/System/Temperature4"] = self.battery.temperature_4
        self._dbusservice["/System/Temperature4Name"] = utils.TEMPERATURE_4_NAME

        # Voltage control
        self._dbusservice["/Info/BatteryLowVoltage"] = self.battery.min_battery_voltage
        self._dbusservice["/Info/MaxChargeVoltage"] = (
            round(self.battery.control_voltage + utils.VOLTAGE_DROP, 2) if self.battery.control_voltage is not None else None
        )
        self._dbusservice["/Info/MaxChargeCellVoltage"] = (
            round(self.battery.max_battery_voltage / self.battery.cell_count, 3)
            if self.battery.max_battery_voltage is not None and self.battery.cell_count is not None
            else None
        )

        # Charge control
        self._dbusservice["/Info/MaxChargeCurrent"] = self.battery.control_charge_current
        self._dbusservice["/Info/MaxDischargeCurrent"] = self.battery.control_discharge_current

        # Voltage and charge control info (custom dbus paths)
        self._dbusservice["/Info/ChargeMode"] = self.battery.charge_mode
        self._dbusservice["/Info/ChargeModeDebug"] = self.battery.charge_mode_debug
        self._dbusservice["/Info/ChargeModeDebugFloat"] = self.battery.charge_mode_debug_float
        self._dbusservice["/Info/ChargeModeDebugBulk"] = self.battery.charge_mode_debug_bulk
        self._dbusservice["/Info/ChargeLimitation"] = self.battery.charge_limitation
        self._dbusservice["/Info/DischargeLimitation"] = self.battery.discharge_limitation

        # Updates from cells
        self._dbusservice["/System/MinVoltageCellId"] = self.battery.get_min_cell_desc()
        self._dbusservice["/System/MaxVoltageCellId"] = self.battery.get_max_cell_desc()
        self._dbusservice["/System/MinCellVoltage"] = self.battery.get_min_cell_voltage()
        self._dbusservice["/System/MaxCellVoltage"] = self.battery.get_max_cell_voltage()
        self._dbusservice["/Balancing"] = self.battery.get_balancing()
        self._dbusservice["/Heating"] = self.battery.get_heating()
        self._dbusservice["/Info/HeatingCurrent"] = self.battery.heater_current
        self._dbusservice["/Info/HeatingPower"] = self.battery.heater_power
        self._dbusservice["/Info/HeatingTemperatureStart"] = self.battery.heater_temperature_start
        self._dbusservice["/Info/HeatingTemperatureStop"] = self.battery.heater_temperature_stop

        # Update the alarms
        self.battery.protection.set_previous()
        self._dbusservice["/Alarms/LowVoltage"] = self.battery.protection.low_voltage
        self._dbusservice["/Alarms/LowCellVoltage"] = self.battery.protection.low_cell_voltage
        # disable high voltage warning temporarly, if loading to bulk voltage and bulk voltage reached is 30 minutes ago
        self._dbusservice["/Alarms/HighVoltage"] = (
            self.battery.protection.high_voltage
            if (self.battery.soc_reset_requested is False and self.battery.soc_reset_last_reached < int(time()) - (60 * 30))
            else 0
        )
        self._dbusservice["/Alarms/HighCellVoltage"] = (
            self.battery.protection.high_cell_voltage
            if (self.battery.soc_reset_requested is False and self.battery.soc_reset_last_reached < int(time()) - (60 * 30))
            else 0
        )
        self._dbusservice["/Alarms/LowSoc"] = self.battery.protection.low_soc
        self._dbusservice["/Alarms/HighChargeCurrent"] = self.battery.protection.high_charge_current
        self._dbusservice["/Alarms/HighDischargeCurrent"] = self.battery.protection.high_discharge_current
        self._dbusservice["/Alarms/CellImbalance"] = self.battery.protection.cell_imbalance
        self._dbusservice["/Alarms/InternalFailure"] = self.battery.protection.internal_failure
        self._dbusservice["/Alarms/HighChargeTemperature"] = self.battery.protection.high_charge_temperature
        self._dbusservice["/Alarms/LowChargeTemperature"] = self.battery.protection.low_charge_temperature
        self._dbusservice["/Alarms/HighTemperature"] = self.battery.protection.high_temperature
        self._dbusservice["/Alarms/LowTemperature"] = self.battery.protection.low_temperature
        self._dbusservice["/Alarms/BmsCable"] = self.bms_cable_alarm if utils.BMS_CABLE_ALARM else 0
        self._dbusservice["/Alarms/HighInternalTemperature"] = self.battery.protection.high_internal_temperature
        self._dbusservice["/Alarms/FuseBlown"] = self.battery.protection.fuse_blown

        # cell voltages
        if utils.BATTERY_CELL_DATA_FORMAT > 0:
            try:
                voltage_sum = 0
                for i in range(len(self.battery.cells)):
                    voltage = self.battery.cells[i].voltage
                    cellpath = "/Cell/%s/Volts" if (utils.BATTERY_CELL_DATA_FORMAT & 2) else "/Voltages/Cell%s"
                    self._dbusservice[cellpath % (str(i + 1))] = voltage
                    if utils.BATTERY_CELL_DATA_FORMAT & 1:
                        self._dbusservice["/Balances/Cell%s" % (str(i + 1))] = self.battery.get_cell_balancing(i)
                    if voltage:
                        voltage_sum += voltage
                pathbase = "Cell" if (utils.BATTERY_CELL_DATA_FORMAT & 2) else "Voltages"
                self._dbusservice["/%s/Sum" % pathbase] = round(voltage_sum, 2)
                self._dbusservice["/%s/Diff" % pathbase] = round(
                    self.battery.get_max_cell_voltage() - self.battery.get_min_cell_voltage(),
                    3,
                )
            except Exception:
                # set error code, to show in the GUI that something is wrong
                self.battery.manage_error_code(8)

                exception_type, exception_object, exception_traceback = sys.exc_info()
                file = exception_traceback.tb_frame.f_code.co_filename
                line = exception_traceback.tb_lineno
                logger.error("Non blocking exception occurred: " + f"{repr(exception_object)} of type {exception_type} in {file} line #{line}")

        # Calculate average current for the last 300 cycles
        self.battery.previous_current_avg = self.battery.current_avg
        if self.battery.current_calc is not None:
            self.battery.current_avg_lst.append(self.battery.current_calc)
            # delete oldest value
            if len(self.battery.current_avg_lst) > 300:
                del self.battery.current_avg_lst[0]

            self.battery.current_avg = round(
                sum(self.battery.current_avg_lst) / len(self.battery.current_avg_lst),
                2,
            )
        else:
            self.battery.current_avg = None

        self._dbusservice["/CurrentAvg"] = self.battery.current_avg

        # Update TimeToGo and/or TimeToSoC
        try:
            # if Time-To-Go or Time-To-SoC is enabled

            if (
                self.battery.capacity is not None
                and self.battery.current_avg is not None
                and (utils.TIME_TO_GO_ENABLE or len(utils.TIME_TO_SOC_POINTS) > 0)
                and (int(time()) - self.battery.time_to_soc_update >= utils.TIME_TO_SOC_RECALCULATE_EVERY)
            ):
                self.battery.time_to_soc_update = int(time())

                percent_per_seconds = abs(self.battery.current_avg / (self.battery.capacity / 100)) / 3600

                # Update TimeToGo item
                if utils.TIME_TO_GO_ENABLE and percent_per_seconds is not None:

                    # Get settings from dbus
                    settings_battery_life = self.get_settings_with_values(
                        get_bus("com.victronenergy.settings"),
                        "com.victronenergy.settings",
                        "/Settings/CGwacs/BatteryLife",
                    )
                    settings_hub4mode = self.get_settings_with_values(
                        get_bus("com.victronenergy.settings"),
                        "com.victronenergy.settings",
                        "/Settings/CGwacs/Hub4Mode",
                    )

                    hub4mode = int(settings_hub4mode["Settings"]["CGwacs"]["Hub4Mode"]) if "Settings" in settings_hub4mode else None
                    state = (
                        int(settings_battery_life["Settings"]["CGwacs"]["BatteryLife"]["State"])
                        if "Settings" in settings_battery_life and "State" in settings_battery_life["Settings"]["CGwacs"]["BatteryLife"]
                        else None
                    )

                    if (
                        hub4mode == 1
                        and state != 9
                        and "Settings" in settings_battery_life
                        and "MinimumSocLimit" in settings_battery_life["Settings"]["CGwacs"]["BatteryLife"]
                        and "SocLimit" in settings_battery_life["Settings"]["CGwacs"]["BatteryLife"]
                    ):
                        # Optimized without BatteryLife
                        if state >= 10 and state <= 12:
                            time_to_go_soc = int(float(settings_battery_life["Settings"]["CGwacs"]["BatteryLife"]["MinimumSocLimit"]))
                            logger.debug(f"Time-to-Go: Use /Settings/CGwacs/BatteryLife/MinimumSocLimit: {time_to_go_soc}")
                        # Optimized with BatteryLife
                        else:
                            time_to_go_soc = int(float(settings_battery_life["Settings"]["CGwacs"]["BatteryLife"]["SocLimit"]))
                            logger.debug(f"Time-to-Go: Use /Settings/CGwacs/BatteryLife/SocLimit: {time_to_go_soc}")
                    # External control
                    # Keep batteries charged
                    # all others fall back to default
                    else:
                        time_to_go_soc = utils.SOC_LOW_WARNING
                        logger.debug(f"Time-to-Go: Use utils.SOC_LOW_WARNING: {time_to_go_soc}")

                    # Update TimeToGo item, has to be a positive int since it's used from dbus-systemcalc-py
                    time_to_go = self.battery.get_time_to_soc(
                        # switch value depending on charging/discharging
                        (time_to_go_soc if self.battery.current_avg < 0 else 100),
                        percent_per_seconds,
                        True,
                    )

                    # Check that time_to_go is not None and current is not near zero
                    self._dbusservice["/TimeToGo"] = abs(int(time_to_go)) if time_to_go is not None and abs(self.battery.current_avg) > 0.1 else None

                # Update TimeToSoc items
                if len(utils.TIME_TO_SOC_POINTS) > 0:
                    for num in utils.TIME_TO_SOC_POINTS:
                        self._dbusservice["/TimeToSoC/" + str(num)] = (
                            self.battery.get_time_to_soc(num, percent_per_seconds) if self.battery.current_avg else None
                        )

        except Exception:
            # set error code, to show in the GUI that something is wrong
            self.battery.manage_error_code(8)

            exception_type, exception_object, exception_traceback = sys.exc_info()
            file = exception_traceback.tb_frame.f_code.co_filename
            line = exception_traceback.tb_lineno
            logger.error("Non blocking exception occurred: " + f"{repr(exception_object)} of type {exception_type} in {file} line #{line}")

        # calculate history values every 60 seconds
        if utils.HISTORY_ENABLE and int(time()) - self.history_calculated_last_time > 60:
            self.battery.history_calculate_values()
            self.history_calculated_last_time = int(time())

        # save settings every 15 seconds to dbus
        if int(time()) % 15 == 0:
            self.save_current_battery_state()

        if self.battery.soc is not None:
            logger.debug("logged to dbus [%s]" % str(round(self.battery.soc, 2)))
            self.battery.log_cell_data()

        # get all paths from the dbus service
        if utils.PUBLISH_BATTERY_DATA_AS_JSON:
            all_items = self._dbusservice._dbusnodes["/"].GetItems()

            # Convert dbus data types to python native data types
            all_items = {key: self.dbus_to_python(value["Value"]) for key, value in all_items.items()}

            # Filter out unwanted keys
            filtered_data = {key: value for key, value in all_items.items() if not key.startswith("/Settings") and key != "/JsonData"}

            # Set empty lists to empty string
            filtered_data = {key: "" if value == [] else value for key, value in filtered_data.items()}

            # Convert all '' values to None (so they are exported as null in JSON)
            filtered_data = {key: (None if value == "" else value) for key, value in filtered_data.items()}

            cascaded_data_json = json.dumps(self.cascade_data(filtered_data))

            # publish the data to the JsonData path
            self._dbusservice["/JsonData"] = cascaded_data_json
