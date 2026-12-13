idf_component_register(SRCS "main.cpp" "face.cpp" "network.cpp" INCLUDE_DIRS "."
    REQUIRES esp32_s3_touch_lcd_1_85B bsp_extra
    PRIV_REQUIRES esp_app_format esp_timer esp_driver_usb_serial_jtag esp_hw_support esp_http_client esp_http_server esp_wifi esp_netif nvs_flash mbedtls esp-tls lwip tcp_transport)
