import { describe, expect, it } from "vitest";
import { chartLabels } from "./IpoNearCards";
describe("IPO chart label lanes", () => {
  it("keeps BONFIG, TONBO and cramped EDELALTS labels outside the price path", () => {
    for(const price of [678,1000,12345]) {
      const labels=chartLabels([{text:`buy point ₹${price}`},{text:`today ₹${price}`,right:true},{text:`IPO price ₹${price}`},{text:"5% zone",right:true}]);
      for(const l of labels) expect(l.y).toBeLessThan(40);
      for(let i=0;i<labels.length;i++) for(let j=i+1;j<labels.length;j++) {
        const a=labels[i]!,b=labels[j]!,aw=a.text.length*6.5,bw=b.text.length*6.5;
        const ax=a.x-(a.right?aw:0),bx=b.x-(b.right?bw:0);
        expect(Math.abs(a.y-b.y)>=14 || ax+aw+8<=bx || bx+bw+8<=ax).toBe(true);
      }
    }
  });
});
