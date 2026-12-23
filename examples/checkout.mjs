import { Kaiso } from '../kaiso.mjs';

if (new URL(process.env.KAISO_ORIGIN).hostname !== "localhost") throw Error("Local demo only");
const api = new Kaiso(process.env.KAISO_ORIGIN, process.env.KAISO_KEY);
console.log(await api.menu('demo'));
console.log(await api.availability('2030-05-01', 2));
const customer = {customer_name:'Demo', customer_phone:'+000000000'};
console.log(await api.reserve({...customer, date:'2030-05-01', time:'20:00',
  guests:2, policy_accepted:true}, 'demo-js-book'));
console.log(await api.order({...customer, restaurant_id:'demo', order_type:'pickup',
  payment_method:'cash', items:[{product_id:'rice', quantity:1}]}, 'demo-js-cart'));
