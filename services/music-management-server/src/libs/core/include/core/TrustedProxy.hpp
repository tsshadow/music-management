/*
 * Copyright (C) 2026 Teun Schriks
 *
 * This file is part of LMS.
 *
 * LMS is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * LMS is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with LMS.  If not, see <http://www.gnu.org/licenses/>.
 */

#pragma once

#include <string>
#include <string_view>
#include <vector>

// The `trusted-proxies` setting: the peers whose X-Forwarded-For Wt believes when
// `behind-reverse-proxy` is on (docs/designs/lms-reverse-proxy/).
namespace lms::core::trustedProxy
{
    // Splits one configured value into its entries. A value from the environment may hold
    // several entries separated by spaces as well as commas, the way NGINX_TRUSTED_PROXY does.
    [[nodiscard]] std::vector<std::string> splitEntries(std::string_view value);

    // True when the entry is an IPv4 or IPv6 address, or such an address with a prefix length
    // of at least 1. A prefix length of 0 (0.0.0.0/0, ::/0) is refused: it trusts every peer, so
    // any client could name its own address.
    [[nodiscard]] bool isValidEntry(std::string_view entry);
} // namespace lms::core::trustedProxy
