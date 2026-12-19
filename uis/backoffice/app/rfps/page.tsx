"use client";
import {useEffect, useRef} from "react";
import {mount} from "./tickets";

export default function Requests(){
  const root=useRef<HTMLElement>(null);
  useEffect(()=>mount(root.current!),[]);
  return <main ref={root} style={{maxWidth:960,margin:"3rem auto",padding:"1rem",lineHeight:1.55}} />;
}
