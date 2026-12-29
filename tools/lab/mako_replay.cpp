// SPDX-License-Identifier: LGPL-2.1-or-later
// Feed OpenGLid.log on stdin. No game, graphics context or asset access.
#include <iostream>
#include "sable_trace.h"

int main() {
    using namespace sabletrace;
    unsigned records=0,failed=0,changed=0;
    std::string line;
    while (std::getline(std::cin,line)) {
        if (line.find("Mako extras:")==0) std::cout<<line<<'\n';
        if (line.find("Mako trace limit reached")==0)
            std::cerr<<"Trace capped at "<<limit<<" candidates\n";
        if (line.find("Mako1 ")!=0) continue;
        std::istringstream input(line);
        input.imbue(std::locale::classic());
        std::string version,boundary,outcome,original,extra;
        input>>version>>boundary>>outcome>>original;
        Record r{};
        r.fields([&](auto&... values){ (input>>...>>values); });
        if (!input || input>>extra || !r.gates.mask || !r.candidate.batches ||
            !sable::family(r.candidate.palette)) {
            std::cerr<<"Invalid Mako record "<<records+1<<'\n';
            return 2;
        }
        ++records;
        Frame pose{};
        const auto d=solve(r.candidate,r.gates,r.flyby,r.behind(),pose);
        const auto current=signature(d);
        const bool mismatch=current!=original || r.clear!=r.behind();
        changed+=mismatch;
        failed+=!d.fit;
        std::cout<<"frame="<<r.frame<<" source="<<std::hex<<r.source<<" palette="<<r.candidate.palette
                 <<" mask="<<r.gates.mask<<" next="<<r.interruption<<std::dec<<" end="<<boundary
                 <<" sky="<<r.gates.top<<r.gates.bottom<<" bars="<<r.gates.bars
                 <<" panels="<<r.gates.panels<<" rear="<<r.gates.rear<<" departure="<<r.gates.departure
                 <<" split="<<r.split<<" clear="<<r.behind()<<" result="<<current<<" outcome="<<outcome;
        if (mismatch) std::cout<<" recorded="<<original<<" clear="<<r.clear;
        std::cout<<'\n';
    }
    std::cerr<<"candidates="<<records<<" failed="<<failed<<" changed="<<changed<<'\n';
    return !records || std::cin.bad() ? 2 : changed ? 1 : 0;
}
