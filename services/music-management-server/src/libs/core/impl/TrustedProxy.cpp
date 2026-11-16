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

#include "core/TrustedProxy.hpp"

#include <boost/asio/ip/address.hpp>
#include <boost/asio/ip/network_v4.hpp>
#include <boost/asio/ip/network_v6.hpp>
#include <boost/system/error_code.hpp>

namespace lms::core::trustedProxy
{
    std::vector<std::string> splitEntries(std::string_view value)
    {
        constexpr std::string_view separators{ ", \t\r\n" };

        std::vector<std::string> entries;
        std::size_t pos{};
        while (pos < value.size())
        {
            const std::size_t start{ value.find_first_not_of(separators, pos) };
            if (start == std::string_view::npos)
                break;

            std::size_t end{ value.find_first_of(separators, start) };
            if (end == std::string_view::npos)
                end = value.size();

            entries.emplace_back(value.substr(start, end - start));
            pos = end;
        }
        return entries;
    }

    bool isValidEntry(std::string_view entry)
    {
        if (entry.empty())
            return false;

        const std::string text{ entry };
        boost::system::error_code ec;

        if (text.find('/') == std::string::npos)
        {
            boost::asio::ip::make_address(text, ec);
            return !ec;
        }

        if (text.find(':') == std::string::npos)
        {
            const boost::asio::ip::network_v4 network{ boost::asio::ip::make_network_v4(text, ec) };
            return !ec && network.prefix_length() > 0;
        }

        const boost::asio::ip::network_v6 network{ boost::asio::ip::make_network_v6(text, ec) };
        return !ec && network.prefix_length() > 0;
    }
} // namespace lms::core::trustedProxy
