class Master:
    def flash_program(self, address: int, data: bytes, callback: Callable[[int], None] | None = None) -> None:
        """Convenience function for flash programming.

        This method programs flash memory on the slave in chunks, handling
        the details of breaking up large transfers into smaller pieces.
        It's not part of the XCP Specification but provides a convenient
        way to program flash memory.

        Parameters
        ----------
        address : int
            The memory address to program
        data : bytes
            The data bytes to program
        callback : Callable[[int], None], optional
            A callback function that is called with the percentage of completion,
            by default None

        Note
        ----
        This method uses the program and programNext methods internally.
        It automatically uses the programming-specific parameters from the
        slave properties (maxCtoPgm, maxBsPgm, minStPgm, masterBlockMode).
        """
        # Use the generalized downloader to program the flash
        self._generalized_downloader(
            address=address,
            data=data,
            maxCto=self.slaveProperties.pgmProcessor.maxCtoPgm,
            maxBs=self.slaveProperties.pgmProcessor.maxBsPgm,
            minSt=self.slaveProperties.pgmProcessor.minStPgm,
            master_block_mode=self.slaveProperties.pgmProcessor.masterBlockMode,
            dl_func=self.program,
            dl_next_func=self.programNext,
            callback=callback,
        )
